"""Versioned synthetic pilot/main study; no hosted-model or physical claims."""

import argparse
from collections import Counter
from datetime import datetime, timezone
import gzip
import hashlib
import json
from pathlib import Path
import platform
import random
import statistics
import subprocess
import sys
import time

from energy_orchestration.model import generate
from energy_orchestration.runner import replay, run
from energy_orchestration.simulator import digest

ROOT = Path(__file__).resolve().parents[1]


def dump(path, value):
    data = (json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(gzip.compress(data, mtime=0) if path.suffix == ".gz" else data)


def load(path):
    data = path.read_bytes()
    return json.loads(gzip.decompress(data) if path.suffix == ".gz" else data)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def percentile(values, quantile):
    data = sorted(values)
    index = (len(data) - 1) * quantile
    lower = int(index)
    upper = min(lower + 1, len(data) - 1)
    return data[lower] + (data[upper] - data[lower]) * (index - lower)


def analysis(rows, arms, bootstrap_samples):
    summaries = {}
    for arm in arms:
        selected = [r for r in rows if r["arm_id"] == arm["arm_id"]]
        valid = [r for r in selected if r["score"] is not None]
        latencies = [t for row in valid for t in row["decision_ms"]]
        summaries[arm["arm_id"]] = {
            "scheduled": len(selected), "attempted": len(selected), "unattempted": 0,
            "valid": len(valid), "failed": len(selected) - len(valid),
            "mean_objective": statistics.mean(r["score"]["objective"] for r in valid) if valid else None,
            "mean_unmet_critical_kwh": statistics.mean(r["score"]["unmet_critical_kwh"] for r in valid) if valid else None,
            "mean_unmet_other_kwh": statistics.mean(r["score"]["unmet_other_kwh"] for r in valid) if valid else None,
            "worst_objective": max((r["score"]["objective"] for r in valid), default=None),
            "fallbacks": sum(r["score"]["fallbacks"] for r in valid),
            "external_infeasibility_intervals": sum(r["score"]["external_infeasibility_intervals"] for r in valid),
            "decision_latency_p50_ms": percentile(latencies, 0.5) if latencies else None,
            "decision_latency_p95_ms": percentile(latencies, 0.95) if latencies else None,
            "max_balance_fraction": max((r["score"]["abs_balance_kwh"] /
                                          max(r["score"]["gross_boundary_kwh"], 1e-12) for r in valid), default=None)}
    primary = {}
    for metric in ("objective", "unmet_critical_kwh", "unmet_other_kwh"):
        indexed = {(r["scenario_id"], r["arm_id"]): r for r in rows}
        scenarios = sorted({r["scenario_id"] for r in rows})
        pairs = [(indexed[(sid, "mpc-vintage-96")], indexed[(sid, "rule")]) for sid in scenarios]
        if any(a["score"] is None or b["score"] is None for a, b in pairs):
            primary[metric] = {"status": "not_estimated", "reason": "failed primary episode; no successful-case filtering"}
            continue
        differences = [a["score"][metric] - b["score"][metric] for a, b in pairs]
        rng = random.Random(731)
        means = [statistics.mean(rng.choices(differences, k=len(differences))) for _ in range(bootstrap_samples)]
        primary[metric] = {"status": "reported", "mean_paired_difference_mpc_minus_rule": statistics.mean(differences),
                           "interval_95": [percentile(means, 0.025), percentile(means, 0.975)],
                           "independent_synthetic_blocks": len(pairs),
                           "method": "paired block percentile bootstrap; synthetic sampling distribution only"}
    interactions = []
    indexed = {(r["scenario_id"], r["arm_id"]): r for r in rows}
    for sid in sorted({r["scenario_id"] for r in rows}):
        cells = [indexed[(sid, name)] for name in ("robust-vintage-96", "mpc-vintage-96",
                                                  "robust-persistence-96", "mpc-persistence-96")]
        if all(c["score"] is not None for c in cells):
            values = [c["score"]["objective"] for c in cells]
            interactions.append({"scenario_id": sid, "difference_of_differences":
                                 (values[0] - values[1]) - (values[2] - values[3])})
    return {"arms": summaries, "primary": primary,
            "exploratory_policy_forecast_interaction": interactions,
            "failure_types": dict(Counter(r["failure"]["reason"] for r in rows if r["failure"]))}


def verify_freeze(protocol):
    freeze = load(ROOT / "experiments/freeze.json")
    for name, expected in freeze["files"].items():
        if sha(ROOT / name) != expected:
            raise ValueError("frozen file changed: " + name)
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    for name, expected in freeze["files"].items():
        data = subprocess.check_output(["git", "show", f"{revision}:{name}"], cwd=ROOT)
        if hashlib.sha256(data).hexdigest() != expected:
            raise ValueError("freeze not committed before execution")
    if protocol["main_seeds"] != list(range(100, 130)):
        raise ValueError("unexpected main sampling frame")
    return revision, freeze


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["pilot", "main", "replay"])
    args = parser.parse_args()
    protocol = load(ROOT / "experiments/protocol.json")
    if args.mode == "replay":
        results = load(ROOT / "reports/main.json")
        counts = Counter()
        for row in results["runs"]:
            path = ROOT / row["record_path"]
            if sha(path) != row["record_sha256"]:
                raise ValueError("record digest mismatch")
            result = replay(load(path))
            counts["runs"] += 1
            counts["decisions"] += result["decisions"]
            counts["failed_runs"] += result["failed"]
        print(json.dumps({"status": "PASS", **counts}, sort_keys=True))
        return
    if args.mode == "main":
        revision, freeze = verify_freeze(protocol)
    else:
        revision, freeze = "pilot-working-tree", None
    destination = ROOT / f"reports/{args.mode}.json"
    if destination.exists():
        raise ValueError("retain first outcomes; choose a new protocol/run instead of overwriting")
    seeds = protocol["pilot_seeds"] if args.mode == "pilot" else protocol["main_seeds"]
    rows = []
    started_at = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    started = time.perf_counter()
    for seed in seeds:
        scenario = generate(seed, protocol["intervals"])
        for arm in protocol["arms"]:
            record = run(scenario, arm)
            path = ROOT / f"reports/{args.mode}-runs/{scenario.scenario_id}-{arm['arm_id']}.json.gz"
            dump(path, record)
            row = {"scenario_id": scenario.scenario_id, "regime": scenario.regime,
                   "arm_id": arm["arm_id"], "score": record["score"], "failure": record["failure"],
                   "record_path": str(path.relative_to(ROOT)), "record_sha256": sha(path),
                   "decision_ms": [t["decision_ms"] for t in record["timings"]]}
            rows.append(row)
        print(f"{args.mode} seed {seed}: {len(rows)} complete attempts", flush=True)
    output = {"study_id": protocol["protocol_id"], "stage": args.mode,
              "started_at": started_at, "finished_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
              "code_revision": revision, "freeze": freeze, "protocol_sha256": sha(ROOT / "experiments/protocol.json"),
              "environment": {"python": sys.version, "executable": sys.executable, "platform": platform.platform()},
              "runs": rows, "analysis": analysis(rows, protocol["arms"], protocol["bootstrap_samples"]),
              "elapsed_seconds": time.perf_counter() - started,
              "provider_calls": 0, "provider_spend_eur": 0,
              "limitations": protocol["limitations"]}
    dump(destination, output)
    print(json.dumps({"result": str(destination.relative_to(ROOT)), "elapsed_seconds": output["elapsed_seconds"],
                      "failures": output["analysis"]["failure_types"]}))


if __name__ == "__main__":
    main()

