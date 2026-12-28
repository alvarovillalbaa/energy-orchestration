"""Exclusive source freeze, first feasibility diagnostic and exact replay."""

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "src"))
sys.path.insert(0, str(HERE))
import reachability as model


def write_new(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as stream:
        stream.write(model.canonical(value) + b"\n")


def inventory():
    names = ("README.md", "protocol.json", "site-inputs.json", "reachability.py", "study.py",
             "tests/test_reachability.py", "tests/test_study.py", "development-checks.json")
    return {name: model.sha((HERE / name).read_bytes()) for name in names}


def dependencies():
    owner = HERE.parents[1]
    names = ["docs/research/2026/2026-11-17/continuous-battery-domain-v1.md",
             "successors/joint-thermal-dispatch-v1/optimizer.py",
             "successors/joint-thermal-dispatch-v1/input-contract.json",
             "successors/joint-thermal-dispatch-v1/freeze.json",
             "successors/joint-thermal-dispatch-v1/input-seal.json"]
    names.extend(model.predecessor().NATIVE_PINS)
    return {name: model.sha((owner / name).read_bytes()) for name in names}


def freeze():
    model.predecessor()
    model.require(not (HERE / "results/study.json").exists(), "first diagnostic already exists")
    write_new(HERE / "freeze.json", {"schema": "en03-continuous-battery-freeze/1.0.0", "files": inventory(),
              "dependencies": dependencies(),
              "predecessor_sha256": model.PREDECESSOR_SHA,
              "registration": "Local exploratory numerical refinement after seeing finite v1 outcomes; before first full continuous-battery diagnostic. No blinded confirmation.",
              "frozen_at_utc": datetime.now(timezone.utc).isoformat(), "source_copy_bytes": 0})


def freeze_check():
    value = model.predecessor().strict_json((HERE / "freeze.json").read_bytes())
    model.require(value["files"] == inventory() and value["dependencies"] == dependencies()
                  and value["predecessor_sha256"] == model.PREDECESSOR_SHA,
                  "frozen source, protocol or site schedules changed")


def envelope(path, value):
    return {"schema_version": "0.1.0", "artifact_id": "EN-03:" + value["run_id"], "project_id": "EN-03",
            "artifact_type": "ContinuousBatteryFeasibilityDiagnostic", "producer_version": model.VERSION,
            "payload_path": path.name, "payload_sha256": model.sha(path.read_bytes()), "payload_schema": model.VERSION,
            "evidence_class": "simulated", "units": {"power": "kW", "electrical_energy": "kWh",
            "thermal_energy": "kWh_th", "temperature": "degC", "time": "UTC"},
            "provenance": {"source_refs": ["en03-continuous-battery-feasibility-v1"],
                "created_at": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
                "producer_revision": value["source_sha256"], "parent_artifact_ids": ["EN-05:" + value["admission_id"],
                    "EN-03:" + value["prior_study_run_id"]]},
            "limitations": ["Exact rational time-discrete continuous-battery reachability on an unchanged finite thermal graph; no continuous thermal model or energy optimum.",
                            "Reused invented schedules, zero empirical observations, no native lattice Simulator execution or physical authority."]}


def validate_envelope(artifact, path, value):
    expected = envelope(path, value)
    # Creation time is metadata, not a replayed scientific variable.
    expected["provenance"]["created_at"] = artifact.get("provenance", {}).get("created_at")
    model.require(artifact == expected and isinstance(expected["provenance"]["created_at"], str),
                  "diagnostic envelope domain, source, units or payload identity changed")


def bounded_read(path, limit=16_000_000):
    model.require(path is not None and path.is_file() and path.stat().st_size <= limit, "bounded input file required")
    with path.open("rb") as stream:
        value = stream.read(limit + 1)
    model.require(len(value) <= limit, "input grew beyond registered bound")
    return value


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("freeze", "run", "replay"))
    parser.add_argument("--admission", type=Path)
    parser.add_argument("--prior-study", type=Path)
    parser.add_argument("--seal", type=Path)
    parser.add_argument("--seal-sha256")
    parser.add_argument("--decision-time")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if args.operation == "freeze":
        freeze()
        print(json.dumps({"status": "source_and_site_inputs_frozen"}))
        return
    freeze_check()
    if args.out is None or args.seal_sha256 is None or args.decision_time is None:
        parser.error("run/replay require --out, --seal-sha256 and explicit logical --decision-time")
    sidecar = args.out.with_name(args.out.name + ".artifact.json")
    if args.operation == "run":
        model.require(not args.out.exists() and not sidecar.exists(), "refusing first evidence overwrite")
    raw, prior = bounded_read(args.admission), bounded_read(args.prior_study)
    seal = model.predecessor().strict_json(bounded_read(args.seal))
    protocol = model.predecessor().strict_json((HERE / "protocol.json").read_bytes())
    value = model.evaluate(raw, seal, args.seal_sha256, args.decision_time, prior, protocol)
    if args.operation == "run":
        write_new(args.out, value)
        write_new(sidecar, envelope(args.out, value))
    else:
        model.require(args.out.read_bytes() == model.canonical(value) + b"\n", "complete first scientific bytes changed")
        validate_envelope(model.predecessor().strict_json(sidecar.read_bytes()), args.out, value)
    print(json.dumps({k: value[k] for k in ["run_id", "processed_conditions", "feasible_conditions", "infeasible_conditions", "error_conditions"]}, sort_keys=True))
    if value["error_conditions"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
