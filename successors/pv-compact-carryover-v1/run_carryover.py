"""Capture and replay the compact-service carryover comparison."""

import argparse
from fractions import Fraction as Q
from functools import cache
from pathlib import Path
import sys

from carryover import condition, contiguous, daily, maximize


HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("pv-compact-cyclic-service-v1")
PRIOR = OWNER / "docs/results/2026/11-27/pv-compact-cyclic-service-verification.json"
METHOD = ("README.md", "protocol.json", "carryover.py", "run_carryover.py", "audit_carryover.py", "tests/test_carryover.py")
CLOCKS = ("observed_runs", "arbitrary_repetition")
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"

sys.path.insert(0, str(PARENT))
import run_compact as compact
from run_compact import ARMS, ARTIFACT, WORKSPACE, claim, digest, encoded, need, read
sys.path.pop(0)


def bind(exchange):
    plan = read(HERE / "protocol.json")
    need(digest(PRIOR) == plan["parent_receipt_sha256"], "pinned compact parent receipt")
    receipt = read(PRIOR)
    need(receipt["status"] == "PASS", "admitted compact parent")
    for locator, pin in receipt["files_sha256"].items():
        need(digest(OWNER / locator) == pin, f"unchanged compact parent artifact {locator}")
    settings, grid, admitted, excluded, parent_freeze = compact.bind(exchange)
    parent_pin = receipt["files_sha256"]["successors/pv-compact-cyclic-service-v1/results/study.json"]
    parent = compact.recorded(compact.admit(parent_freeze, receipt["freeze_sha256"]), parent_pin)
    need(parent["admitted_dates"] == len(admitted) and parent["excluded_missing_quarter_indices"] == excluded,
         "same compact parent cohort")
    freeze = {"version": plan["version"], "exchange_sha256": parent["exchange_sha256"],
              "parent_receipt_sha256": plan["parent_receipt_sha256"],
              "files_sha256": {p: digest(HERE / p) for p in METHOD}}
    return plan, settings, grid, admitted, excluded, parent, freeze


def admit(freeze, pin):
    need(digest(FREEZE) == pin and read(FREEZE) == freeze, "externally pinned carryover freeze")
    return {"version": freeze["version"], "freeze_sha256": pin, "exclusive_first_capture": True}


def recorded(marker, pin):
    need(read(OUT / "first-attempt.json") == marker, "exclusive carryover capture")
    study = OUT / "study.json"
    need(digest(study) == pin, "externally pinned carryover result")
    return read(study)


def compute(plan, settings, grid, admitted, excluded, parent, pin):
    runs = contiguous(admitted)
    capacity = Q(settings["usable_stock_Wh"]) * grid.energy_units_per_Wh
    cases = {date: compact.cases(blocks, grid) for date, blocks in admitted.items()}
    results = {}
    for watts in settings["directional_cap_W"]:
        cap = watts * grid.power_units_per_W
        previous = parent["by_gate_W"][str(watts)]["dates"]
        cards = {}
        for index, arm in enumerate(ARMS):
            least_cyclic = min(row["arms"][arm]["basis_points"] for row in previous)

            @cache
            def metrics(level):
                return {date: daily(blocks[index], level, cap, grid) for date, blocks in cases.items()}

            rows = {}
            for percentage in plan["handoff_retention_percent"]:
                retention = Q(percentage, 100)
                comparisons = {}
                for clock in CLOCKS:
                    def check(level):
                        return condition(metrics(level), runs, cap, capacity, retention, clock)

                    level, openings, blocker = maximize(check, grid.fraction_steps)
                    comparisons[clock] = {"basis_points": level, "next_blocker": blocker,
                                          "minimum_opening_Wh": [x / grid.energy_units_per_Wh for x in openings]}
                rows[str(percentage)] = comparisons
            cards[arm] = {"least_daily_cyclic_basis_points": least_cyclic, "retention": rows}
        results[str(watts)] = cards
    return {"version": plan["version"], "freeze_sha256": pin, "exchange_sha256": parent["exchange_sha256"],
            "observed_runs": runs, "excluded_missing_quarter_indices": excluded, "by_gate_W": results}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("seal", "capture", "replay"))
    parser.add_argument("--exchange", type=Path, default=WORKSPACE / ARTIFACT)
    parser.add_argument("--freeze-sha256")
    parser.add_argument("--study-sha256")
    args = parser.parse_args()
    *inputs, freeze = bind(args.exchange)
    if args.action == "seal":
        need(not OUT.exists(), "uncaptured carryover version")
        claim(FREEZE, freeze)
        print(digest(FREEZE))
        return
    marker = admit(freeze, args.freeze_sha256)
    if args.action == "capture":
        OUT.mkdir()
        claim(OUT / "first-attempt.json", marker)
    else:
        recorded(marker, args.study_sha256)
    result = compute(*inputs, args.freeze_sha256)
    file = OUT / "study.json"
    if args.action == "capture":
        claim(file, result)
    else:
        need(file.read_bytes() == encoded(result), "byte-identical carryover replay")
    print(digest(file))


if __name__ == "__main__":
    main()
