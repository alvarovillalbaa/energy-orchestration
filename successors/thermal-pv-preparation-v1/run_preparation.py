"""Bind and replay the preceding-day battery preparation study."""

import argparse
from collections import Counter
from fractions import Fraction as Q
from itertools import product
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("thermal-pv-battery-sizing-v1")
sys.path.insert(0, str(PARENT))
import run_sizing as parent
from run_sizing import CAPS, arguments, claim, digest, encode, need, read
from prepare import capacities, ranges, starts

RECEIPT = OWNER / "docs/results/2026/11-28/thermal-pv-battery-sizing-verification.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
METHOD = ("README.md", "protocol.json", "prepare.py", "run_preparation.py", "audit_preparation.py", "tests/test_preparation.py")
DAY_SLOTS = 96


def bind(thermal_root, solar_root):
    plan = read(HERE / "protocol.json")
    need(digest(RECEIPT) == plan["parent_receipt_sha256"], "pinned battery-sizing receipt")
    receipt = read(RECEIPT)
    need(receipt["status"] == "PASS" and all(digest(OWNER / name) == pin for name, pin in receipt["files_sha256"].items()),
         "unchanged sizing results")
    plant, solar, series, _, predecessor_freeze = parent.bind(thermal_root, solar_root)
    parent_pin = receipt["files_sha256"][str((PARENT / "results/study.json").relative_to(OWNER))]
    prior = parent.recorded(parent.admit(predecessor_freeze, receipt["freeze_sha256"]), parent_pin)
    expected = {"study": plan["study"], "parent_receipt_sha256": plan["parent_receipt_sha256"],
                "parent_study_sha256": parent_pin, "source_hashes": predecessor_freeze["source_hashes"],
                "files_sha256": {p: digest(HERE / p) for p in METHOD}}
    return plant, solar, series, prior, expected


def admit(freeze, pin):
    need(digest(FREEZE) == pin and read(FREEZE) == freeze, "externally pinned battery preparation method")
    return {"study": freeze["study"], "freeze_sha256": pin, "exclusive_first_capture": True}


def recorded(marker, pin):
    path = OUT / "study.json"
    need(read(OUT / "first-attempt.json") == marker, "original preparation capture")
    need(digest(path) == pin, "externally pinned preparation outcome")
    return read(path)


def join_designs(prior, cases, tag):
    for mode in CAPS:
        old = cases[mode]
        design = prior["summary"][tag]["common_design"] if mode == "fixed_scenario" else old["minimum_design"]
        need(design is not None, "inherited feasible sizing result")
        yield mode, Q(old["cap_kW"]), Q(design["opening_kWh"]), Q(design["capacity_kWh"])


def case_report(tape, plant, cap, target, nameplate, solver):
    data = None if tape is None else solver(tape, cap, plant, target, nameplate)
    same = [] if data is None else starts(data, nameplate)
    open_capacity = [] if data is None else starts(data)
    return {"cap_kW": cap, "target_kWh": target, "inherited_capacity_kWh": nameplate,
            "capacity_by_start": None if data is None else list(ranges(data)),
            "latest_with_inherited_capacity": max(same, default=None),
            "latest_with_any_capacity": max(open_capacity, default=None)}


def expand(entries):
    return [value for left, right, value in entries for _ in range(left, right + 1)]


def group_summary(cards, plant):
    available = [r for r in cards if r["capacity_by_start"] is not None]
    common = set(range(DAY_SLOTS + 1))
    counts = Counter()
    for r in available:
        values = expand(r["capacity_by_start"])
        nameplate = r["inherited_capacity_kWh"]
        possible = starts(values, nameplate)
        common.intersection_update(possible)
        counts["full_day_inherited_capacity"] += 0 in possible
        counts["full_day_with_any_capacity"] += values[0] is not None
        counts["latest_start_improves_with_more_capacity"] += r["latest_with_inherited_capacity"] != r["latest_with_any_capacity"]
    histogram = Counter(DAY_SLOTS - r["latest_with_inherited_capacity"] for r in available
                        if r["target_kWh"] > plant.opening and r["latest_with_inherited_capacity"] is not None)
    return {"eligible": len(available), "no_complete_predecessor": len(cards) - len(available),
            "requires_preparation": sum(r["target_kWh"] > plant.opening for r in available),
            "latest_lead_quarter_histogram_for_higher_target": dict(sorted(histogram.items())),
            "latest_start_common_to_all_eligible": max(common, default=None) if available else None,
            **counts}


def evaluate(plant, solar, series, prior, marker, *, solver=capacities):
    _, _, pairs = solar
    tags = sorted({tag for tag, _ in series})
    earlier = {b: (a, values[:DAY_SLOTS]) for (a, b), values in pairs.items()}
    rows = []
    for (dates, tag), saved in zip(product(pairs, tags), prior["rows"], strict=True):
        need(tuple(saved["dates"]) == dates and saved["forcing"] == tag, "inherited complete cohort")
        previous = earlier.get(dates[0])
        tape = None if previous is None else tuple(n - p for n, p in zip(
            series[tag, "baseline"][:DAY_SLOTS], previous[1], strict=True))
        cases = {mode: case_report(tape, plant, cap, target, size, solver)
                 for mode, cap, target, size in join_designs(prior, saved["cases"], tag)}
        rows.append({"dates": dates, "forcing": tag, "preparation_date": previous[0] if previous else None, "cases": cases})
    need(len(rows) == 225, "retain every parent outcome")
    summary = {tag: {mode: group_summary([r["cases"][mode] for r in rows if r["forcing"] == tag], plant)
                     for mode in CAPS} for tag in tags}
    return {"study": marker["study"], "freeze_sha256": marker["freeze_sha256"], "slots_per_preparation_day": DAY_SLOTS,
            "rows": rows, "summary": summary}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "capture", "replay"))
    arguments(cli)
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    *inputs, freeze = bind(args.thermal_root, args.solar_root)
    if args.action == "seal":
        need(not OUT.exists(), "fresh battery preparation study")
        claim(FREEZE, freeze)
        print(digest(FREEZE))
        return
    marker = admit(freeze, args.freeze_sha256)
    if args.action == "capture":
        OUT.mkdir()
        claim(OUT / "first-attempt.json", marker)
    else:
        recorded(marker, args.study_sha256)
    result = evaluate(*inputs, marker)
    path = OUT / "study.json"
    if args.action == "capture":
        claim(path, result)
    else:
        need(path.read_bytes() == encode(result), "byte-identical preparation replay")
    print(digest(path))


if __name__ == "__main__":
    main()
