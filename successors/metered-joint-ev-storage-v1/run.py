"""Run a service-matched joint EV and battery counterfactual."""

import argparse
from fractions import Fraction as Q
from hashlib import file_digest
import importlib.util
import json
from pathlib import Path
import sys

from day import bracket, infer_sessions


HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
WORKSPACE = HERE.parents[2]
PARENT = HERE.parent / "metered-ev-battery-v1"
RECEIPT = OWNER / "docs/results/2026/11-25/metered-ev-battery-verification.json"
FROZEN = ("README.md", "protocol.json", "frontier.py", "day.py", "run.py", "tests/test_joint.py")


def require(ok, label):
    if not ok:
        raise ValueError(label)


def digest(p):
    with p.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def load(p):
    return json.loads(p.read_bytes())


def encoded(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), default=str) + "\n").encode()


def sources(plan):
    require(digest(RECEIPT) == plan["parent_receipt_sha256"], "pinned fixed-schedule receipt")
    signed = load(RECEIPT)
    manifest = PARENT / "freeze.json"
    require(signed["status"] == "PASS" and digest(manifest) == signed["freeze_sha256"], "accepted parent")
    for path, pin in load(manifest)["files_sha256"].items():
        require(digest(PARENT / path) == pin, f"unchanged parent file {path}")
    for name, pin in signed["scientific_sha256"].items():
        require(digest(PARENT / "results" / f"{name}.json") == pin, f"unchanged parent result {name}")
    parent = load(PARENT / "protocol.json")
    for path, pin in parent["input_sha256"].items():
        require(digest(WORKSPACE / path) == pin, f"unchanged producer artifact {path}")
    require((parent["capacity_kWh"], parent["bus_rate_kW"], parent["one_way_efficiency"],
             parent["extension_hours"]) == (2, 1, "9/10", 2), "same battery and window model")
    return parent, load(PARENT / "results/study.json"), signed


def imports():
    sys.path.insert(0, str(PARENT))
    try:
        import inputs
        spec = importlib.util.spec_from_file_location("fixed_ev_peak_model", PARENT / "model.py")
        model = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(model)
    finally:
        sys.path.pop(0)
    return inputs, model


def summarize(rows):
    joint = [x["joint"] for x in rows]
    fixed = [min(x["fixed_optima_kW"].values()) for x in rows]
    definite = [p - v["attained_upper_kW"] for p, v in zip(fixed, joint, strict=True)]
    possible = [p - v["lower_kW"] for p, v in zip(fixed, joint, strict=True)]
    return {"days": len(rows), "certified_improvement_days": sum(v > 0 for v in definite),
            "certified_tie_days": sum(v == 0 for v in possible),
            "unresolved_strict_improvement_days": sum(a == 0 and b > 0 for a, b in zip(definite, possible, strict=True)),
            "mean_improvement_lower_kW": sum(definite) / len(rows), "mean_improvement_upper_kW": sum(possible) / len(rows),
            "greatest_certified_improvement_kW": max(definite), "greatest_possible_improvement_kW": max(possible),
            "target_met": {
                **{key: sum(x["fixed_optima_kW"][key] <= x["target_kW"] for x in rows) for key in ("recorded", "shift")},
                "best_fixed": sum(p <= x["target_kW"] for p, x in zip(fixed, rows, strict=True)),
                "joint": sum(x["joint"]["target_met"] for x in rows)
            }}


def study(plan, pin, parent, data, receipt):
    inputs, model = imports()
    paired, counts, sessions, tape = inputs.paired_days(parent)
    require(tape == receipt["hour_tape_sha256"] and sessions == receipt["counts"]["sessions"],
            "exact meter and EN-05 release tape")
    physical = tuple(map(Q, (parent["capacity_kWh"], parent["bus_rate_kW"], parent["one_way_efficiency"])))
    scale = 1000 // plan["precision_W"]
    rows, counted = [], 0
    for item, reference in zip(paired, data["days"], strict=True):
        require(all(item[k] == reference[k] for k in ("day", "status", "quality")), "unchanged complete calendar")
        row = {k: item[k] for k in ("day", "status", "quality")}
        if item["status"] in ("analyzed", "no_charge"):
            for k in ("recorded_net", "recorded_ev", "shifted_ev"):
                require(item[k] == list(map(Q, reference[k])), "exact accepted metered and scheduling values")
            ev = item["recorded_ev"]
            background = [a - b for a, b in zip(item["recorded_net"], ev, strict=True)]
            windows = infer_sessions(ev, parent["extension_hours"])
            counted += len(windows)
            fixed = {k: Q(v["peak_kW"]) for k, v in reference["conditional_optima"].items()}
            best = min(fixed.values())
            base = model.optimum(background, *physical)["peak_kW"]
            target = Q(4, 5) * Q(reference["arms"]["recorded"]["daily_peak_kW"])
            result = bracket(background, windows, physical, best, base, target, scale)
            if item["status"] == "no_charge":
                require(result["lower_kW"] == result["attained_upper_kW"] == fixed["recorded"] == fixed["shift"],
                        "exact no-charge control")
            row.update({"windows": windows, "recorded_peak_kW": Q(reference["arms"]["recorded"]["daily_peak_kW"]),
                        "target_kW": target, "fixed_optima_kW": fixed,
                        "background_only_lower_bound_kW": base, "joint": result})
        rows.append(row)
    require(len(rows) == 366 and counted == sessions and counts == {
        "analyzed": 73, "no_charge": 14, "unavailable": 271, "boundary_censored": 8
    }, "full inherited schedule and refusals")
    summary = {kind: summarize([r for r in rows if r["status"] == kind]) for kind in ("analyzed", "no_charge")}
    return {"status": "PASS", "version": plan["version"], "freeze_sha256": pin, "source_tape_sha256": tape,
            "counts": {**counts, "sessions": sessions}, "summary": summary, "days": rows}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("freeze", "capture", "replay"))
    cli.add_argument("--freeze-sha256")
    args = cli.parse_args()
    plan = load(HERE / "protocol.json")
    parents = sources(plan)
    freeze = HERE / "freeze.json"
    expected = {"version": plan["version"], "before_first_joint_feasibility": True,
                "files_sha256": {p: digest(HERE / p) for p in FROZEN}}
    if args.action == "freeze":
        with freeze.open("xb") as stream:
            stream.write(encoded(expected))
        print(digest(freeze))
        return
    pin = args.freeze_sha256
    require(digest(freeze) == pin and load(freeze) == expected, "external pin and unchanged joint study")
    out = HERE / "results"
    if args.action == "capture":
        out.mkdir()

    def keep(name, item):
        path = out / name
        value = encoded(item)
        if args.action == "capture":
            with path.open("xb") as stream:
                stream.write(value)
        else:
            require(path.read_bytes() == value, f"byte-identical replay {name}")

    keep("first-attempt.json", {"freeze_sha256": pin, "exclusive": True})
    result = study(plan, pin, *parents)
    keep("study.json", result)
    print(json.dumps({"status": "PASS", "counts": result["counts"],
                      "study_sha256": digest(out / "study.json")}))


if __name__ == "__main__":
    main()
