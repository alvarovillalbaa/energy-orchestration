"""Bind the PV source and replay the fractional midnight model."""

import argparse
from fractions import Fraction as Q
from functools import cache
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
PARENT = HERE.with_name("pv-efficiency-standby-v1")
sys.path.insert(0, str(PARENT))
import run_frontier as efficiency
from run_frontier import OWNER, claim, digest, encode, need, read
from retention import daily, efficiency_boundary, retention_boundary

RECEIPT = "docs/results/2026/11-27/pv-efficiency-standby-verification.json"
METHOD = ("README.md", "protocol.json", "retention.py", "run_retention.py",
          "audit_retention.py", "tests/test_retention.py")
FREEZE = HERE / "freeze.json"
STUDY = HERE / "results/study.json"
ATTEMPT = HERE / "results/first-attempt.json"


def bind(independent=False):
    plan = read(HERE / "protocol.json")
    receipt_pin = plan["parent_receipt_sha256"]
    need(digest(OWNER / RECEIPT) == receipt_pin, "efficiency receipt pin")
    card = read(OWNER / RECEIPT)
    old = read(PARENT / "protocol.json")
    need(card["status"] == "PASS" and card["study"] == old["study"] and old["dataset"] == plan["dataset"],
         "accepted parent scope and source")
    for file, pin in card["files_sha256"].items():
        need(digest(OWNER / file) == pin, "pinned efficiency artifact")
    efficiency.check_freeze(old, card["freeze_sha256"])
    old_attempt = read(PARENT / "results/first-attempt.json")
    ancestor = read(PARENT / "results/study.json")
    need(old_attempt == {"study": old["study"], "freeze_sha256": card["freeze_sha256"], "exclusive": True}
         and ancestor["freeze_sha256"] == card["freeze_sha256"], "explicit parent outcome")
    scope, source, obligations, notes, original_audit = efficiency.bind(old, independent=independent)
    pin_export = read(PARENT / "results/export-manifest.json")
    meta = {"study": plan["study"], "before_first_fractional_midnight": True,
            "parent_receipt_sha256": receipt_pin, "parent_export_files": len(pin_export),
            "files_sha256": {name: digest(HERE / name) for name in METHOD}}
    return plan, old, scope, source, obligations, notes, original_audit, ancestor, meta


def coordinates(source, notes, old):
    dates, raw_runs, spans, unit, capacity = efficiency.identity(source, notes, old)
    count = spans[0][1]
    runs = [(a // count, b // count) for a, b in raw_runs]
    return dates, runs, spans, unit, capacity


def blocks(source, gate, arm, daily_service):
    original, _, summary, grid, ceiling, _, archive, _ = source
    max_power = int(gate) * grid.power_units_per_W
    levels = {r["date"]: r["basis_points"] for r in daily_service["by_gate"][gate][arm]["rows"]}
    need(list(levels) == list(archive), "original service order")
    result = []
    for date, profile in archive.items():
        for mean, extremes in summary.summaries(*profile, grid, ceiling)[original.ARMS.index(arm)]:
            target = mean * levels[date]
            result.append(tuple((min(max_power, max(0, p - target)), max(0, target - p), n)
                                for p, n in extremes))
    return result


def calculate(plan, old, scope, source, obligations, notes, ancestor, pin):
    dates, runs, spans, unit, capacity = coordinates(source, notes, old)
    es = tuple(map(Q, plan["efficiency_interval"]))
    rs = tuple(map(Q, plan["retention_interval"]))
    result = {}
    for gate in scope["gates_W"]:
        result[gate] = {}
        for arm in scope["summaries"]:
            tape = blocks(source, gate, arm, obligations)
            power_excluded = [date for date, (lo, hi) in zip(dates, spans, strict=True)
                              if any(d > int(gate) * unit for block in tape[lo:hi] for _, d, _ in block)]
            master = ancestor["frontiers"][gate][arm]
            need(power_excluded == master["power_infeasible_dates"], "original converter exclusions")
            values = {}
            for label in plan["standby_W"]:
                standby = Q(label)

                @cache
                def summit(eta):
                    return daily(tape, spans, eta, standby, unit)

                arms = {}
                for name in ("chronological", "any_order"):
                    repeat = name == "any_order"
                    by_retention = {}
                    by_efficiency = {}
                    for key in plan["retention_slices"]:
                        row = ({"minimum": None, "opening_power_slot_units": None, "evaluations": 0}
                               if power_excluded else efficiency_boundary(summit, tape, runs, capacity,
                                                                          Q(key), standby, unit, es, repeat))
                        grid = (3600 // source[3].seconds) * unit
                        opening = row.pop("opening_power_slot_units")
                        row["opening_Wh"] = [s / grid for s in opening] if opening is not None else None
                        by_retention[key] = row
                    for key in plan["efficiency_slices"]:
                        by_efficiency[key] = None if power_excluded else retention_boundary(
                            summit(Q(key)), runs, capacity, rs, plan["retention_bisections"], repeat
                        )
                    need(by_retention["1"]["minimum"] == (
                        Q(prior_value) if (prior_value := master[name]["min_efficiency"][str(standby)]) is not None else None
                    ), "retention-one efficiency control")
                    arms[name] = {"by_retention": by_retention, "by_efficiency": by_efficiency}
                values[label] = arms
            result[gate][arm] = {"power_excluded": power_excluded, "by_standby_W": values}
    return {"study": plan["study"], "freeze_sha256": pin, "admitted_dates": dates,
            "runs": notes["runs"], "excluded": notes["excluded"], "frontiers": result}


def admit(plan, metadata, pin):
    need(digest(FREEZE) == pin and read(FREEZE) == metadata, "pinned retention method")
    return {"study": plan["study"], "freeze_sha256": pin, "exclusive_first_capture": True}


def recorded(marker, pin):
    need(read(ATTEMPT) == marker, "retention first attempt")
    need(digest(STUDY) == pin, "pinned retention result")
    return read(STUDY)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("seal", "capture", "replay"))
    parser.add_argument("--freeze-sha256")
    parser.add_argument("--study-sha256")
    args = parser.parse_args()
    plan, old, scope, source, obligations, notes, _, ancestor, metadata = bind()
    if args.action == "seal":
        need(not ATTEMPT.exists(), "unattempted version")
        claim(FREEZE, metadata)
        print(digest(FREEZE))
        return
    marker = admit(plan, metadata, args.freeze_sha256)
    if args.action == "capture":
        ATTEMPT.parent.mkdir()
        claim(ATTEMPT, marker)
        claim(STUDY, calculate(plan, old, scope, source, obligations, notes, ancestor, args.freeze_sha256))
    else:
        recorded(marker, args.study_sha256)
        need(STUDY.read_bytes() == encode(calculate(plan, old, scope, source, obligations, notes, ancestor, args.freeze_sha256)),
             "byte-identical midnight retention replay")
    print(digest(STUDY))


if __name__ == "__main__":
    main()
