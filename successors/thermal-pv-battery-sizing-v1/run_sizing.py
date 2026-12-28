"""Bind and replay the fixed-grid battery sizing comparison."""

import argparse
from collections import Counter
from fractions import Fraction as Q
from itertools import product
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("thermal-pv-grid-cap-v1")
sys.path.insert(0, str(PARENT))
import run_grid_cap as parent
from run_grid_cap import claim, digest, encode, need, read
from sizing import classify, minimum_design, requirements

RECEIPT = OWNER / "docs/results/2026/11-28/thermal-pv-grid-cap-verification.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
METHOD = ("README.md", "protocol.json", "sizing.py", "run_sizing.py", "audit_sizing.py", "tests/test_sizing.py")
CAPS = ("matched_baseline", "fixed_scenario")


def bind(thermal_root, solar_root):
    plan = read(HERE / "protocol.json")
    need(digest(RECEIPT) == plan["parent_receipt_sha256"], "pinned grid-cap receipt")
    receipt = read(RECEIPT)
    need(receipt["status"] == "PASS" and all(digest(OWNER / name) == pin for name, pin in receipt["files_sha256"].items()),
         "unchanged parent results")
    _, plant, solar, series, parent_freeze = parent.bind(thermal_root, solar_root)
    parent_pin = receipt["files_sha256"][str((PARENT / "results/study.json").relative_to(OWNER))]
    saved = parent.recorded(parent.marker(parent_freeze, receipt["freeze_sha256"]), parent_pin)
    need(plant.opening == plant.closing == 1 and plant.capacity == 2, "unchanged one-kWh opening and two-kWh capacity")
    freeze = {"study": plan["study"], "parent_receipt_sha256": plan["parent_receipt_sha256"],
              "parent_study_sha256": parent_pin, "source_hashes": parent_freeze["source_hashes"],
              "files_sha256": {name: digest(HERE / name) for name in METHOD}}
    return plant, solar, series, saved, freeze


def admit(freeze, pin):
    need(digest(FREEZE) == pin and read(FREEZE) == freeze, "externally pinned battery sizing method")
    return {"study": freeze["study"], "freeze_sha256": pin, "exclusive_first_capture": True}


def recorded(marker, pin):
    path = OUT / "study.json"
    need(read(OUT / "first-attempt.json") == marker, "original battery sizing capture")
    need(digest(path) == pin, "externally pinned battery sizing outcome")
    return read(path)


def cases(solar, series, parent_result):
    _, _, dates = solar
    scenarios = sorted({tag for tag, _ in series})
    for ((window, pv), tag), prior in zip(product(dates.items(), scenarios), parent_result["rows"], strict=True):
        need(tuple(prior["dates"]) == window and prior["forcing"] == tag, "same window and forcing as parent")
        tape = tuple(n - p for n, p in zip(series[tag, "treatment"], pv, strict=True))
        yield window, tag, tape, Q(prior["arms"]["baseline"]["with_battery_kW"])


def summary(rows, ceilings, plant):
    output = {}
    for tag, cap in ceilings.items():
        selected = [r for r in rows if r["forcing"] == tag]
        fixed = [r["cases"]["fixed_scenario"]["requirements"] for r in selected]
        output[tag] = {"fixed_cap_kW": cap, "common_design": minimum_design(fixed, plant),
                       "changes_required": {key: dict(Counter(r["cases"][key]["changes_required"] for r in selected))
                                            for key in CAPS}}
    return output


def evaluate(plant, solar, series, parent_result, marker):
    _, _, pairs = solar
    rows = []
    eligible = tuple(cases(solar, series, parent_result))
    ceilings = {}
    for _, tag, _, cap in eligible:
        ceilings[tag] = max(ceilings.get(tag, Q(0)), cap)
    for window, tag, tape, matched in eligible:
        result = {}
        for key, cap in zip(CAPS, (matched, ceilings[tag]), strict=True):
            bounds = requirements(tape, cap, plant)
            design = minimum_design([bounds], plant)
            result[key] = {"cap_kW": cap, "requirements": bounds, "minimum_design": design,
                           "changes_required": classify(bounds, design, plant)}
        rows.append({"dates": window, "forcing": tag, "cases": result})
    need(len(pairs) == 75 and len(rows) == 225, "complete inherited case roster")
    return {"study": marker["study"], "freeze_sha256": marker["freeze_sha256"], "window_count": len(pairs),
            "rows": rows, "summary": summary(rows, ceilings, plant)}


def arguments(cli):
    cli.add_argument("--thermal-root", type=Path, default=OWNER.parent / "demand-flexibility")
    cli.add_argument("--solar-root", type=Path, default=OWNER.parent / "solar-capture")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "capture", "replay"))
    arguments(cli)
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    *inputs, freeze = bind(args.thermal_root, args.solar_root)
    if args.action == "seal":
        need(not OUT.exists(), "fresh sizing study")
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
        need(path.read_bytes() == encode(result), "byte-identical sizing replay")
    print(digest(path))


if __name__ == "__main__":
    main()
