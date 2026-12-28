"""Bind the ordered EN-01 projection and run the inherited EN-03 cases."""

import argparse
from collections import Counter
from fractions import Fraction as Q
from itertools import product
from pathlib import Path
import sys

from native import WIDTH, evaluate_native, profiles

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("thermal-pv-battery-sizing-v1")
sys.path.insert(0, str(PARENT))
import run_sizing as parent
from run_sizing import CAPS, arguments, claim, digest, encode, need, read
from sizing import minimum_design

RECEIPT = OWNER / "docs/results/2026/11-28/thermal-pv-battery-sizing-verification.json"
PROJECTION = "successors/pv-ten-second-ramps-v1/power.csv.gz"
PROJECTION_RECEIPT = "docs/results/2026/11-25/pv-ten-second-ramps-verification.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
METHOD = ("README.md", "protocol.json", "native.py", "run_native.py", "audit_native.py", "tests/test_native.py")
ARMS = ("quarter_boundaries", "native_order")


def bind(thermal_root, solar_root):
    plan = read(HERE / "protocol.json")
    need(digest(RECEIPT) == plan["parent_receipt_sha256"], "pinned battery sizing receipt")
    receipt = read(RECEIPT)
    need(receipt["status"] == "PASS" and all(digest(OWNER / p) == h for p, h in receipt["files_sha256"].items()),
         "unchanged sizing artifacts")
    plant, solar, series, _, previous_freeze = parent.bind(thermal_root, solar_root)
    path = PARENT / "results/study.json"
    pin = receipt["files_sha256"][str(path.relative_to(OWNER))]
    earlier = parent.recorded(parent.admit(previous_freeze, receipt["freeze_sha256"]), pin)
    source = solar_root / PROJECTION
    record = solar_root / PROJECTION_RECEIPT
    exchange_path = solar_root / parent.parent.PV_PATHS[-1]
    exchange = read(exchange_path)
    need(digest(source) == plan["projection_sha256"] == read(record)["projection_sha256"]
         == exchange["source"]["projection_sha256"] and digest(record) == plan["projection_receipt_sha256"],
         "native projection is the producer's compact exchange input")
    freeze = {"study": plan["study"], "parent_receipt_sha256": plan["parent_receipt_sha256"],
              "parent_study_sha256": pin, "source_hashes": previous_freeze["source_hashes"] | {
                  "projection_receipt_sha256": plan["projection_receipt_sha256"],
                  "projection_sha256": plan["projection_sha256"]},
              "files_sha256": {name: digest(HERE / name) for name in METHOD}}
    return plant, solar, series, earlier, source, exchange, freeze


def admit(freeze, pin):
    need(digest(FREEZE) == pin and read(FREEZE) == freeze, "externally pinned native sizing method")
    return {"study": freeze["study"], "freeze_sha256": pin, "exclusive_first_capture": True}


def recorded(marker, pin):
    path = OUT / "study.json"
    need(read(OUT / "first-attempt.json") == marker and digest(path) == pin, "externally pinned native sizing outcome")
    return read(path)


def assessment(energy, peak, original, plant):
    status = "discharge_power" if peak > plant.discharge else "terminal_energy" if energy["unbounded_increment_kWh"] < 0 else "feasible"
    bounds = energy | {"status": status}
    design = minimum_design([bounds], plant)
    opening, nameplate = Q(original["opening_kWh"]), Q(original["capacity_kWh"])
    inherited_passes = status == "feasible" and opening >= energy["opening_floor_kWh"] and nameplate >= max(
        energy["drawdown_kWh"], opening + energy["terminal_headroom_kWh"])
    return {"requirements": bounds, "minimum_design": design, "inherited_design_passes": inherited_passes}


def compare_case(tape, load, means, saved, plant, solver):
    cap = Q(saved["cap_kW"])
    peak, boundaries, ordered = solver(tape, load, cap, plant)
    old = saved["minimum_design"]
    need(old is not None, "exact quarter-average design exists")
    coarse = max(Q(0), *(n - p - cap for n, p in zip(load, means, strict=True)))
    need(peak >= coarse and boundaries["unbounded_increment_kWh"] == ordered["unbounded_increment_kWh"]
         <= Q(saved["requirements"]["unbounded_increment_kWh"]), "power and Jensen directions")
    for term in ("opening_floor_kWh", "drawdown_kWh", "terminal_headroom_kWh"):
        need(Q(saved["requirements"][term]) <= boundaries[term] <= ordered[term], "nested exact storage bounds")
    result = {name: assessment(energy, peak, old, plant) for name, energy in zip(ARMS, (boundaries, ordered), strict=True)}
    return {"cap_kW": cap, "inherited_design": old, "coarse_peak_discharge_kW": coarse, "native_peak_discharge_kW": peak,
            "increment_loss_kWh": Q(saved["requirements"]["unbounded_increment_kWh"]) - ordered["unbounded_increment_kWh"],
            **result}


def summarize(rows, tags, plant):
    result = {}
    for tag in tags:
        selected = [row["cases"] for row in rows if row["forcing"] == tag]
        result[tag] = {}
        for mode in CAPS:
            cards = [r[mode] for r in selected]
            result[tag][mode] = {
                "maximum_increment_loss_kWh": max(r["increment_loss_kWh"] for r in cards),
                "native_peak_increases": sum(r["native_peak_discharge_kW"] > r["coarse_peak_discharge_kW"] for r in cards),
                "status_counts": dict(Counter(r["native_order"]["requirements"]["status"] for r in cards)),
                "quarter_design_passes_native": sum(r["native_order"]["inherited_design_passes"] for r in cards),
                "quarter_design_passes_at_native_totals": sum(r["quarter_boundaries"]["inherited_design_passes"] for r in cards),
                "order_increases_minimum_design": sum(r["native_order"]["minimum_design"] != r["quarter_boundaries"]["minimum_design"]
                                                      for r in cards),
            }
            if mode == "fixed_scenario":
                result[tag][mode]["common_native_design"] = minimum_design(
                    (r["native_order"]["requirements"] for r in cards), plant)
                result[tag][mode]["cap_kW"] = cards[0]["cap_kW"]
    return result


def evaluate(plant, solar, series, earlier, source, exchange, marker, *, reader=profiles, solver=evaluate_native):
    ordered, counts = reader(source, exchange)
    complete, _, pairs = solar
    need(list(ordered) == complete and counts == {"projected_rows_checked": 794880, "accepted_quarters_checked": 8729},
         "inherited complete date roster and independent source census")
    tags = sorted({key for key, _ in series})
    rows = []
    for ((dates, means), tag), old in zip(product(pairs.items(), tags), earlier["rows"], strict=True):
        need(tuple(old["dates"]) == dates and old["forcing"] == tag, "unchanged matched pair roster")
        tape = ordered[dates[0]] + ordered[dates[1]]
        need(len(tape) == 192 and all(len(v) == WIDTH and Q(sum(v), WIDTH * 10**6) == p
                                      for v, p in zip(tape, means, strict=True)), "original averages reconstruct exactly")
        cases = {mode: compare_case(tape, series[tag, "treatment"], means, old["cases"][mode], plant, solver) for mode in CAPS}
        rows.append({"dates": dates, "forcing": tag, "cases": cases})
    need(len(rows) == 225, "full sizing cohort")
    return {"study": marker["study"], "freeze_sha256": marker["freeze_sha256"], "source_counts": counts,
            "complete_dates": len(ordered), "two_day_windows": len(pairs), "rows": rows, "summary": summarize(rows, tags, plant)}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "capture", "replay"))
    arguments(cli)
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    *inputs, freeze = bind(args.thermal_root, args.solar_root)
    if args.action == "seal":
        need(not OUT.exists(), "fresh native sizing study")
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
    target = OUT / "study.json"
    if args.action == "capture":
        claim(target, result)
    else:
        need(encode(result) == target.read_bytes(), "byte-identical native sizing replay")
    print(digest(target))


if __name__ == "__main__":
    main()
