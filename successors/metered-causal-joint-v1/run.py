"""Capture or replay the chronological counterpart of the joint peak study."""

import argparse
from collections import deque
from fractions import Fraction as Q
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import sys

from control import forecast, profile, rollout


HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("metered-joint-ev-storage-v1")
RECEIPT = OWNER / "docs/results/2026/11-25/metered-joint-ev-storage-verification.json"
FILES = ("README.md", "protocol.json", "control.py", "run.py", "audit.py", "tests/test_control.py")
MODES = ("tracking", "scheduled")
SCHEDULES = ("clock", "joint")
METRICS = ("peak_kW", "import_kWh", "charged_kWh", "discharged_kWh",
           "terminal_stock_kWh", "conversion_loss_kWh")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def load(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def encoded(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), default=str) + "\n").encode()


def bind(plan):
    require(digest(RECEIPT) == plan["parent_receipt_sha256"], "pinned joint benchmark receipt")
    receipt = load(RECEIPT)
    require(receipt["status"] == "PASS", "verified joint planning benchmark")
    for name, pin in receipt["sha256"].items():
        require(digest(OWNER / name) == pin, f"unchanged joint evidence {name}")
    freeze = load(PARENT / "freeze.json")
    for name, pin in freeze["files_sha256"].items():
        require(digest(PARENT / name) == pin, f"unchanged joint method {name}")
    spec = importlib.util.spec_from_file_location("joint_peak_parent", PARENT / "run.py")
    parent = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(PARENT))
    try:
        spec.loader.exec_module(parent)
        from day import infer_sessions
        from frontier import session
    finally:
        sys.path.pop(0)
    inherited_plan = load(PARENT / "protocol.json")
    fixed, data, pins = parent.sources(inherited_plan)
    joint = load(PARENT / "results/study.json")
    audit = load(PARENT / "results/witness-audit.json")
    require(audit["status"] == "PASS" and audit["study_sha256"] == digest(PARENT / "results/study.json"),
            "accepted polished upper bounds")
    inputs, _ = parent.imports()
    return inputs, fixed, data, pins, joint, audit, infer_sessions, session


def bounds(parent, tighten):
    day = parent["day"]
    result = parent["joint"]
    lo, hi = map(Q, (result["lower_kW"], result["attained_upper_kW"]))
    if day in tighten:
        bound = tighten[day]
        require(lo == Q(bound["lower_kW"]) and hi == Q(bound["original_upper_kW"]),
                "same first-capture bound")
        hi = Q(bound["polished_upper_kW"])
    return lo, hi


def summarise(rows):
    result = {}
    for mode in MODES:
        a = [row["arms"][f"clock_{mode}"]["peak_kW"] for row in rows]
        b = [row["arms"][f"joint_{mode}"]["peak_kW"] for row in rows]
        delta = [i - j for i, j in zip(a, b, strict=True)]
        opportunities = [sum(peak - row["hindsight_peak_kW"][k] for peak, row in zip(a, rows, strict=True))
                         for k in (1, 0)]
        fraction = sorted(sum(delta) / x for x in opportunities) if min(opportunities) > 0 else None
        result[mode] = {
            "clock_minus_joint_mean_kW": sum(delta) / len(rows),
            "improved": sum(x > 0 for x in delta), "worsened": sum(x < 0 for x in delta), "tied": delta.count(0),
            "opportunity_recovery_fraction": fraction,
            "arms": {name: {
                "means": {key: sum(r["arms"][f"{name}_{mode}"][key] for r in rows) / len(rows) for key in METRICS},
                "exceeds_recorded": sum(r["arms"][f"{name}_{mode}"]["peak_kW"] > r["recorded_peak_kW"] for r in rows),
                "attains_20_percent_reduction": sum(r["arms"][f"{name}_{mode}"]["peak_kW"] <= r["target_kW"] for r in rows),
                "mean_gap_to_hindsight_kW": [
                    sum(r["arms"][f"{name}_{mode}"]["peak_kW"] - r["hindsight_peak_kW"][k] for r in rows) / len(rows)
                    for k in (1, 0)]
            } for name in SCHEDULES}
        }
    return result


def study(plan, inputs, fixed, data, pins, prior, review, infer, solver, pin):
    paired, counts, sessions, source = inputs.paired_days(fixed)
    require(source == prior["source_tape_sha256"] == pins["hour_tape_sha256"]
            and {**counts, "sessions": sessions} == prior["counts"], "identical EN-03/05 calendar and source tape")
    cards = dict(capacity=Q(fixed["capacity_kWh"]), rate=Q(fixed["bus_rate_kW"]), eta=Q(fixed["one_way_efficiency"]))
    physical = tuple(cards.values())
    grid = Q(plan["cap_grid_W"], 1000)
    event = fixed["event_hours_utc"]
    tighten = {r["day"]: r for r in review["tightened_bounds"]}
    history = deque(maxlen=plan["profile_days"])
    rows = []
    for item, previously_fixed, previously_joint in zip(paired, data["days"], prior["days"], strict=True):
        row = {key: item[key] for key in ("day", "status", "quality")}
        require(all(old[key] == v for key, v in row.items() for old in (previously_fixed, previously_joint)),
                "same pre-existing date and disposition")
        if item["status"] in ("no_charge", "analyzed"):
            background = [n - e for n, e in zip(item["recorded_net"], item["recorded_ev"], strict=True)]
            windows = infer(item["recorded_ev"], fixed["extension_hours"])
            require([list(x)[:2] for x in windows] == [x[:2] for x in previously_joint["windows"]]
                    and all(w.energy == Q(old[2]) and w.rate == Q(old[3])
                            for w, old in zip(windows, previously_joint["windows"], strict=True)),
                    "same reserved EV cards")
            baseline_peak = max(Q(0), *item["recorded_net"])
            require(baseline_peak == Q(previously_joint["recorded_peak_kW"]), "same recorded import peak")
            peak_bounds = bounds(previously_joint, tighten)
            projection = profile([net for _, net in history])
            forecasts = [forecast(projection, background[:h], len(background)) for h in range(len(background))]
            releases = {card.start: card for card in windows}
            arms = {}
            for mode in MODES:
                for schedule in SCHEDULES:
                    run = rollout(background, releases, forecasts, event, physical, grid, solver,
                                  schedule == "joint", mode)
                    require(run["peak_kW"] >= peak_bounds[0], "within global retrospective lower bound")
                    if schedule == "clock":
                        require([x["ev_kWh"] for x in run["hours"]] == item["shifted_ev"],
                                "exact EN-05 clock commands")
                    if not windows and schedule == "joint":
                        require(run == arms[f"clock_{mode}"], "identical no-charge controls")
                    arms[f"{schedule}_{mode}"] = run
            row.update({"background_kW": background, "windows": windows, "forecast_vintage_days": [d for d, _ in history],
                        "forecasts_kW": forecasts, "recorded_peak_kW": baseline_peak,
                        "target_kW": Q(previously_joint["target_kW"]), "hindsight_peak_kW": peak_bounds,
                        "arms": arms})
            history.append((item["day"], background))
        rows.append(row)
    require(len(rows) == 366 and len(tighten) == 2 and counts["analyzed"] == 73 and counts["no_charge"] == 14,
            "all admitted pairs and refusals")
    summary = {kind: summarise([r for r in rows if r["status"] == kind]) for kind in ("analyzed", "no_charge")}
    primary = summary["analyzed"]["tracking"]
    return {"version": plan["version"], "status": "PASS", "freeze_sha256": pin, "source_tape_sha256": source,
            "counts": {**counts, "sessions": sessions, "modeled_hourly_actions": (73 + 14) * 4 * 24},
            "physical": cards, "event_hours": event,
            "primary_criterion_met": primary["clock_minus_joint_mean_kW"] > 0 and primary["improved"] > primary["worsened"],
            "summary": summary, "days": rows}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("freeze", "capture", "replay"))
    cli.add_argument("--freeze-sha256")
    args = cli.parse_args()
    plan = load(HERE / "protocol.json")
    data = bind(plan)
    path = HERE / "freeze.json"
    payload = {"version": plan["version"], "before_first_chronological_rollout": True,
               "files_sha256": {name: digest(HERE / name) for name in FILES}}
    if args.action == "freeze":
        with path.open("xb") as stream:
            stream.write(encoded(payload))
        print(digest(path))
        return
    pin = args.freeze_sha256
    require(digest(path) == pin and load(path) == payload, "external pin and unchanged chronological study")
    out = HERE / "results"
    if args.action == "capture":
        out.mkdir()

    def retain(name, value):
        target, body = out / name, encoded(value)
        if args.action == "capture":
            with target.open("xb") as stream:
                stream.write(body)
        else:
            require(target.read_bytes() == body, f"byte-identical replay of {name}")

    retain("first-attempt.json", {"freeze_sha256": pin, "exclusive": True})
    result = study(plan, *data, pin)
    retain("study.json", result)
    print(json.dumps({"status": "PASS", "primary_criterion_met": result["primary_criterion_met"],
                      "counts": result["counts"], "study_sha256": digest(out / "study.json")}))


if __name__ == "__main__":
    main()
