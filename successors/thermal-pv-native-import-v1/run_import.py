"""Bind the original three-owner artifacts and solve the import-cap repair."""

import argparse
from fractions import Fraction as Q
from itertools import product
from pathlib import Path
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PREVIOUS = HERE.with_name("thermal-pv-native-sizing-v1")
sys.path.insert(0, str(PREVIOUS))
import run_native as parent
from run_native import CAPS, arguments, claim, digest, encode, need, read
from native import profiles, WIDTH
from import_cap import Tape, minimum_cap

RECEIPT = OWNER / "docs/results/2026/11-28/thermal-pv-native-sizing-verification.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
METHOD = ("README.md", "protocol.json", "import_cap.py", "run_import.py", "audit_import.py", "tests/test_import.py")
MODES = (*CAPS, "common_battery")


def bind(thermal_root, solar_root):
    plan = read(HERE / "protocol.json")
    need(digest(RECEIPT) == plan["parent_receipt_sha256"], "pinned native sizing receipt")
    receipt = read(RECEIPT)
    need(receipt["status"] == "PASS" and all(digest(OWNER / p) == h for p, h in receipt["files_sha256"].items()),
         "unchanged native sizing evidence")
    *inputs, previous = parent.bind(thermal_root, solar_root)
    prior_path = PREVIOUS / "results/study.json"
    pin = receipt["files_sha256"][str(prior_path.relative_to(OWNER))]
    saved = parent.recorded(parent.admit(previous, receipt["freeze_sha256"]), pin)
    freeze = {"study": plan["study"], "parent_receipt_sha256": plan["parent_receipt_sha256"],
              "parent_study_sha256": pin, "source_hashes": previous["source_hashes"],
              "files_sha256": {name: digest(HERE / name) for name in METHOD}}
    return (*inputs, saved), freeze


def census(inputs, reader):
    plant, solar, series, coarse, source, exchange, original = inputs
    native, counts = reader(source, exchange)
    complete, _, pairs = solar
    need(list(native) == complete and counts == original["source_counts"],
         "unchanged native date roster and producer projection counts")
    tags = sorted({tag for tag, _ in series})

    def cases():
        for ((dates, means), tag), old, prior in zip(product(pairs.items(), tags), coarse["rows"], original["rows"], strict=True):
            need(tuple(old["dates"]) == tuple(prior["dates"]) == dates and old["forcing"] == prior["forcing"] == tag,
                 "same case and date identities in both predecessor studies")
            quarters = native[dates[0]] + native[dates[1]]
            need(len(quarters) == 192 and all(len(v) == WIDTH and Q(sum(v), WIDTH * 10**6) == m
                                              for v, m in zip(quarters, means, strict=True)), "PV support and preserved means")
            designs = {}
            for key in CAPS:
                sizing = old["cases"][key]
                native_sizing = prior["cases"][key]
                need(sizing["cap_kW"] == native_sizing["cap_kW"] and sizing["minimum_design"] == native_sizing["inherited_design"],
                     "exact original battery and grid identities")
                designs[key] = sizing["cap_kW"], sizing["minimum_design"], native_sizing["native_order"]["inherited_design_passes"]
            common = coarse["summary"][tag]
            need(common["fixed_cap_kW"] == designs["fixed_scenario"][0], "fixed common grid cap")
            designs["common_battery"] = common["fixed_cap_kW"], common["common_design"], None
            yield dates, tag, quarters, series[tag, "treatment"], designs

    return plant, tags, counts, cases()


def summary(rows, scenarios):
    result = {}
    for tag in scenarios:
        grouped = [row for row in rows if row["forcing"] == tag]
        result[tag] = {}
        for name in MODES:
            cards = [(r["dates"], r["designs"][name]) for r in grouped]
            values = [Q(c["extra_cap_kW"]) for _, c in cards]
            extra = max(values)
            floor = max(Q(c["minimum_cap_kW"]) for _, c in cards)
            result[tag][name] = {"windows": len(cards), "windows_requiring_more_import": sum(v > 0 for v in values),
                                 "median_extra_cap_kW": median(values), "maximum_extra_cap_kW": extra,
                                 "worst_extra_cap_pairs": [d for d, c in cards if extra and Q(c["extra_cap_kW"]) == extra],
                                 "maximum_required_cap_kW": floor}
    return result


def compute(inputs, marker):
    plant, tags, counts, cases = census(inputs, profiles)
    rows = []
    for dates, tag, quarters, loads, designs in cases:
        tape = Tape(quarters, loads, plant)
        arms = {}
        for name, (cap, design, prior_passes) in designs.items():
            cap, opening, capacity = map(Q, (cap, design["opening_kWh"], design["capacity_kWh"]))
            result = minimum_cap(tape, opening, capacity, cap)
            need(prior_passes is None or (result["extra_cap_kW"] == 0) == prior_passes,
                 "prior native sizing feasibility exactly reconciles")
            arms[name] = {"original_cap_kW": cap, "opening_kWh": opening, "capacity_kWh": capacity, **result}
        rows.append({"dates": dates, "forcing": tag, "designs": arms})
    need(len(rows) == 225 and len(tags) == 3, "full unchanged 75-window by three-scenario roster")
    return {"study": marker["study"], "freeze_sha256": marker["freeze_sha256"], "source_counts": counts,
            "rows": rows, "summary": summary(rows, tags)}


def admit(expected, pin):
    need(digest(FREEZE) == pin and read(FREEZE) == expected, "externally pinned native import method")
    return {"study": expected["study"], "freeze_sha256": pin, "exclusive_first_capture": True}


def recorded(marker, pin):
    path = OUT / "study.json"
    need(read(OUT / "first-attempt.json") == marker and digest(path) == pin, "externally pinned native import outcome")
    return read(path)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "capture", "replay"))
    arguments(cli)
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    inputs, freeze = bind(args.thermal_root, args.solar_root)
    if args.action == "seal":
        need(not OUT.exists(), "fresh native import study")
        claim(FREEZE, freeze)
        print(digest(FREEZE))
        return
    marker = admit(freeze, args.freeze_sha256)
    if args.action == "capture":
        OUT.mkdir()
        claim(OUT / "first-attempt.json", marker)
    else:
        recorded(marker, args.study_sha256)
    result = compute(inputs, marker)
    path = OUT / "study.json"
    if args.action == "capture":
        claim(path, result)
    else:
        need(path.read_bytes() == encode(result), "byte-identical native import replay")
    print(digest(path))


if __name__ == "__main__":
    main()
