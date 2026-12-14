"""Measure transfer from verified thermal recovery to site electrical sizing."""

import argparse
from collections import Counter
from fractions import Fraction as Q
from itertools import product
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
SIZING = HERE.with_name("thermal-pv-native-sizing-v1")
IMPORT = HERE.with_name("thermal-pv-native-import-v1")
sys.path[:0] = [str(SIZING), str(IMPORT)]

from import_cap import Tape, minimum_cap
from native import WIDTH, evaluate_native, profiles
import run_native as parent
from run_native import CAPS, arguments, claim, digest, encode, need, read
from sizing import minimum_design

FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
RECEIPTS = "docs/results/2026/11-28"
RECOVERY = "successors/thermal-recovery-deadline-v1/results/study.json"
METHOD = ("README.md", "protocol.json", "run_transfer.py", "audit_transfer.py")
ARMS = ("original", "absolute_peak", "same_hour_headroom")
START, DEADLINE = 20, 24
QUARTERS_PER_HOUR = 4
PREFIX_BINS = START * QUARTERS_PER_HOUR * WIDTH


def receipt(root, name, pin):
    path = root / RECEIPTS / (name + "-verification.json")
    need(digest(path) == pin, f"pinned receipt for {name}")
    record = read(path)
    need(record["status"] == "PASS" and all(digest(root / p) == h for p, h in record["files_sha256"].items()),
         f"verified files for {name}")
    return record


def splice(series, offer, comparison, arm):
    profiles_kw = offer["profiles_kw"]
    old = tuple(map(Q, profiles_kw["treatment"]))
    baseline = tuple(map(Q, profiles_kw["baseline"]))
    path = tuple(map(Q, comparison["deadlines"][str(DEADLINE)]["limits"][arm]["electrical_path_kW"]))
    need(len(series) == 192 and len(old) == len(baseline) == 48 and len(path) == DEADLINE
         and min(path) >= 0, "complete thermal commands in kW")
    replacement = old[:START] + path + baseline[START + DEADLINE:]
    return tuple(load + replacement[i // QUARTERS_PER_HOUR] - old[i // QUARTERS_PER_HOUR]
                 for i, load in enumerate(series))


def bind(thermal_root, solar_root):
    plan = read(HERE / "protocol.json")
    sizing = receipt(OWNER, "thermal-pv-native-sizing", plan["native_sizing_receipt_sha256"])
    receipt(OWNER, "thermal-pv-native-import", plan["native_import_receipt_sha256"])
    need(all(digest(IMPORT / p) == h for p, h in read(IMPORT / "freeze.json")["files_sha256"].items()),
         "pinned import solver and reverse reserve verifier")
    thermal = receipt(thermal_root, "thermal-recovery-deadline", plan["thermal_recovery_receipt_sha256"])
    recovery = read(thermal_root / RECOVERY)
    plant, solar, series, _, source, exchange, parent_freeze = parent.bind(thermal_root, solar_root)
    grid = parent.parent.parent
    offers_path = thermal_root / grid.THERMAL_PATHS[-1]
    need(digest(offers_path) == parent_freeze["source_hashes"]["thermal_payload_sha256"]
         == thermal["source"]["producer_payload_sha256"]["EN-05"],
         "the inherited site thermal commands are pinned")
    offers = {r["scenario_id"]: r for r in read(offers_path)["offers"]}
    pin = sizing["files_sha256"][str((SIZING / "results/study.json").relative_to(OWNER))]
    earlier = parent.recorded(parent.admit(parent_freeze, sizing["freeze_sha256"]), pin)
    design = plan["design"]
    need(recovery["event_end_hour"] == START == design["replacement_starts_at_hour"]
         and design["deadline_hours_after_event"] == DEADLINE and tuple(design["treatments"]) == ARMS
         and tuple(design["battery_sizing_caps"]) == CAPS and design["minimum_grid_cap_floor_kW"] == 0
         and plant.opening == plant.closing == design["fixed_opening_and_closing_floor_kWh"]
         and plant.capacity == design["fixed_capacity_kWh"] and design["solar_sample_seconds"] * WIDTH == 900
         and len(offers) == design["scenarios"] == 3 and len(solar[2]) == design["matched_windows"] == 75
         and set(offers) == set(recovery["comparisons"])
         and recovery["freeze_sha256"] == thermal["files_sha256"][RECOVERY.replace("results/study.json", "freeze.json")],
         "frozen site geometry and producer recovery roles")
    loads = {tag: {"original": series[tag, "treatment"]} for tag in offers}
    for tag, paths in loads.items():
        for arm in ARMS[1:]:
            paths[arm] = splice(paths["original"], offers[tag], recovery["comparisons"][tag], arm)
            need(paths[arm][:START * QUARTERS_PER_HOUR] == paths["original"][:START * QUARTERS_PER_HOUR],
                 "exact preservation of the event and all preceding load")
    freeze = {"study": plan["study"], "design": design,
              "source_hashes": parent_freeze["source_hashes"] | {
                  k: v for k, v in plan.items() if k.endswith("_sha256")} | {
                  "native_sizing_study_sha256": pin, "thermal_recovery_study_sha256": thermal["files_sha256"][RECOVERY]},
              "files_sha256": {name: digest(HERE / name) for name in METHOD}}
    return (plant, solar, source, exchange, earlier, loads), freeze


def census(inputs, reader):
    plant, (complete, _, pairs), source, exchange, earlier, loads = inputs
    ordered, counts = reader(source, exchange)
    need(list(ordered) == complete and counts == earlier["source_counts"], "exact solar cohort and source counts")
    for (dates, tag), old in zip(product(pairs, sorted(loads)), earlier["rows"], strict=True):
        need(list(dates) == old["dates"] and tag == old["forcing"], "exact source case alignment")
        quarters = ordered[dates[0]] + ordered[dates[1]]
        need(all(len(block) == WIDTH and Q(sum(block), WIDTH * 10**6) == mean
                 for block, mean in zip(quarters, pairs[dates], strict=True)), "exact inherited quarter averages")
        yield dates, tag, quarters, loads[tag], old["cases"]


def prefix_certificate(cert):
    if cert["kind"] == "stock":
        return cert["bins"][1] <= PREFIX_BINS
    if cert["kind"] == "discharge_power":
        return cert["bin"] < PREFIX_BINS
    return False


def grid_design(tape, plant, inherited=None):
    if inherited is not None and prefix_certificate(inherited["lower_certificate"]):
        cap = inherited["minimum_cap_kW"]
        if tape.maximum - cap <= plant.discharge and tape.first_failure(cap, plant.opening, plant.capacity) is None:
            return inherited
    result = minimum_cap(tape, plant.opening, plant.capacity, Q(0))
    return {k: result[k] for k in ("minimum_cap_kW", "lower_certificate")}


def battery_design(quarters, loads, cap, plant, solver=evaluate_native):
    peak, _, energy = solver(quarters, loads, cap, plant)
    status = "feasible"
    if peak > plant.discharge:
        status = "discharge_power"
    elif energy["unbounded_increment_kWh"] < 0:
        status = "terminal_energy"
    bounds = energy | {"status": status}
    return {"requirements": bounds, "minimum_design": minimum_design([bounds], plant)}


def changes(original, variant):
    deltas = [b - a for a, b in zip(original, variant, strict=True) if a is not None and b is not None]
    return {"lower": sum(d < 0 for d in deltas), "equal": deltas.count(0), "higher": sum(d > 0 for d in deltas),
            "became_feasible": sum(a is None and b is not None for a, b in zip(original, variant, strict=True)),
            "became_infeasible": sum(a is not None and b is None for a, b in zip(original, variant, strict=True)),
            "both_infeasible": sum(a is None and b is None for a, b in zip(original, variant, strict=True)),
            "min_delta": min(deltas, default=None), "max_delta": max(deltas, default=None)}


def summarize(rows, tags, plant):
    summary = {}
    for tag in sorted(tags):
        selected = [row["arms"] for row in rows if row["forcing"] == tag]
        summary[tag] = {}
        for arm in ARMS:
            grids = [r[arm]["grid"] for r in selected]
            comparison = {
                "grid_cap_kW": changes([Q(r["original"]["grid"]["minimum_cap_kW"]) for r in selected],
                                       [Q(g["minimum_cap_kW"]) for g in grids]),
                "grid_caps_certified_by_unchanged_prefix": sum(prefix_certificate(g["lower_certificate"]) for g in grids),
                "max_grid_cap_kW": max(Q(g["minimum_cap_kW"]) for g in grids),
                "fixed_cap_battery": {},
            }
            for mode in CAPS:
                cards = [r[arm]["battery"][mode] for r in selected]
                old = [r["original"]["battery"][mode] for r in selected]
                entry = {"status_counts": dict(Counter(c["requirements"]["status"] for c in cards))}
                for field in ("capacity_kWh", "opening_kWh"):
                    before, after = ([None if c["minimum_design"] is None else Q(c["minimum_design"][field])
                                      for c in group] for group in (old, cards))
                    entry[field] = changes(before, after)
                if mode == "fixed_scenario":
                    entry["common_design"] = minimum_design(
                        (c["requirements"] | {k: Q(v) for k, v in c["requirements"].items() if k != "status"}
                         for c in cards), plant)
                comparison["fixed_cap_battery"][mode] = entry
            summary[tag][arm] = comparison
    return summary


def compute(inputs, marker):
    plant, _, _, _, earlier, loads = inputs
    rows = []
    for dates, tag, quarters, paths, old in census(inputs, profiles):
        arms = {}
        for arm in ARMS:
            path = paths[arm]
            if arm == "original":
                same_grid = None
                battery = {mode: {key: old[mode]["native_order"][key] for key in ("requirements", "minimum_design")}
                           for mode in CAPS}
            else:
                same_grid = arms["original"]["grid"]
                battery = {mode: battery_design(quarters, path, Q(old[mode]["cap_kW"]), plant) for mode in CAPS}
            arms[arm] = {"grid": grid_design(Tape(quarters, path, plant), plant, same_grid), "battery": battery}
        rows.append({"dates": dates, "forcing": tag,
                     "battery_sizing_caps_kW": {mode: old[mode]["cap_kW"] for mode in CAPS}, "arms": arms})
    return marker | {"source_counts": earlier["source_counts"], "rows": rows, "summary": summarize(rows, loads, plant)}


def admit(freeze, pin):
    need(digest(FREEZE) == pin and read(FREEZE) == freeze, "externally pinned recovery-transfer method")
    return {"study": freeze["study"], "freeze_sha256": pin, "exclusive_first_capture": True}


def recorded(marker, pin):
    path = OUT / "study.json"
    need(read(OUT / "first-attempt.json") == marker and digest(path) == pin, "externally pinned recovery-transfer outcome")
    return read(path)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    arguments(cli)
    cli.add_argument("mode", choices=("seal", "capture", "replay"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    inputs, freeze = bind(args.thermal_root, args.solar_root)
    if args.mode == "seal":
        claim(FREEZE, freeze)
        print(digest(FREEZE))
        return
    marker = admit(freeze, args.freeze_sha256)
    if args.mode == "capture":
        OUT.mkdir(exist_ok=True)
        claim(OUT / "first-attempt.json", marker)
        claim(OUT / "study.json", compute(inputs, marker))
        print(digest(OUT / "study.json"))
    else:
        expected = recorded(marker, args.study_sha256)
        need(encode(compute(inputs, marker)) == encode(expected), "byte-stable replay")
        print(args.study_sha256)


if __name__ == "__main__":
    main()
