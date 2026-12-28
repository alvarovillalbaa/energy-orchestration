"""Measure how much grid charging is needed between the two cap extremes."""

import argparse
from fractions import Fraction as Q
from pathlib import Path
from statistics import median
import sys

from budget import evaluate_tape

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("thermal-pv-surplus-charging-v1")
sys.path.insert(0, str(PARENT))
import run_surplus as parent
from run_surplus import ARMS, Tape, arguments, claim, digest, encode, need, profiles, read, receipt

FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
METHOD = ("README.md", "protocol.json", "budget.py", "run_budget.py", "audit_budget.py", "tests/test_budget.py")
CAPS = ("assisted_minimum", "midpoint", "surplus_minimum")


def bind(thermal_root, solar_root):
    plan = read(HERE / "protocol.json")
    checked = receipt(OWNER, "thermal-pv-surplus-charging", plan["surplus_receipt_sha256"])
    parents, pinned = parent.bind(thermal_root, solar_root)
    (inputs, reference) = parents
    previous = parent.recorded(parent.admit(pinned, checked["freeze_sha256"]), checked["study_sha256"])
    plant = inputs[0]
    fractions = plan["cap_interpolation"]
    need(tuple(fractions) == CAPS and tuple(map(Q, fractions.values())) == (Q(0), Q(1, 2), Q(1))
         and len(previous["rows"]) * len(ARMS) == plan["site_paths"] == 675 and plan["clock_seconds"] == 10
         and (plant.eta_charge, plant.eta_discharge) == (Q(9, 10), Q(9, 10)), "same cohort, endpoints, clock and plant")
    freeze = {"study": plan["study"], "surplus_receipt_sha256": plan["surplus_receipt_sha256"],
              "surplus_study_sha256": checked["study_sha256"],
              "files_sha256": {p: digest(HERE / p) for p in METHOD}}
    return (inputs, reference, previous), freeze


def cases(bound, reader):
    inputs, reference, previous = bound
    combined = zip(parent.cases(inputs, reference, reader), previous["rows"], strict=True)
    for (dates, tag, quarters, paths, prior), surplus in combined:
        need(list(dates) == surplus["dates"] and tag == surplus["forcing"], "same date/scenario roster")
        limits = {}
        for arm in ARMS:
            former = Q(prior["arms"][arm]["grid"]["minimum_cap_kW"])
            earlier = surplus["arms"][arm]
            first, last = Q(earlier["grid_assisted_cap_kW"]), Q(earlier["surplus_only"]["minimum_cap_kW"])
            need(0 <= former == first < last, "matched prior assisted and local-only caps")
            limits[arm] = dict(zip(CAPS, (first, (first + last) / 2, last), strict=True))
        yield dates, tag, quarters, paths, limits


def span(values):
    return {"min": min(values), "median": median(values), "max": max(values)}


def stats(rows, arm, cap):
    cards = [r["arms"][arm][cap] for r in rows]
    charges = [Q(card["minimum_grid_charge_AC_kWh"]) for card in cards]
    supported = [Q(r["arms"][arm]["assisted_minimum"]["minimum_grid_charge_AC_kWh"]) for r in rows]
    original = [Q(r["arms"]["original"][cap]["minimum_grid_charge_AC_kWh"]) for r in rows]
    deltas = [a - b for a, b in zip(charges, original, strict=True)]
    return {"paths": len(cards), "charging_needed": sum(q > 0 for q in charges), "grid_charge_AC_kWh": span(charges),
            "direct_grid_AC_kWh": span([Q(card["direct_grid_AC_kWh"]) for card in cards]),
            "total_grid_AC_kWh": span([Q(card["total_grid_AC_kWh"]) for card in cards]),
            "fraction_of_assisted_energy": span([a / b for a, b in zip(charges, supported, strict=True)]),
            "difference_from_original_grid_charge_AC_kWh": span(deltas),
            "lower_than_original": sum(d < 0 for d in deltas), "higher_than_original": sum(d > 0 for d in deltas)}


def summarize(rows):
    overall = {}
    for cap in CAPS:
        grid = [Q(r["arms"][arm][cap]["minimum_grid_charge_AC_kWh"]) for r in rows for arm in ARMS]
        all_import = [Q(r["arms"][arm][cap]["total_grid_AC_kWh"]) for r in rows for arm in ARMS]
        assisted = [Q(r["arms"][arm]["assisted_minimum"]["minimum_grid_charge_AC_kWh"]) for r in rows for arm in ARMS]
        consumption_delta = [q - Q(r["arms"][arm]["assisted_minimum"]["total_grid_AC_kWh"])
                             for q, (r, arm) in zip(all_import, ((r, a) for r in rows for a in ARMS), strict=True)]
        overall[cap] = {"grid_charge_AC_kWh": span(grid), "charging_needed": sum(q > 0 for q in grid),
                        "fraction_of_assisted_energy": span([x / y for x, y in zip(grid, assisted, strict=True)]),
                        "total_grid_import_change_AC_kWh_from_assisted": span(consumption_delta),
                        "total_grid_import_increased": sum(d > 0 for d in consumption_delta)}
    selected = {tag: [r for r in rows if r["forcing"] == tag] for tag in {row["forcing"] for row in rows}}
    return {"overall": overall, "forcing_and_thermal_path": {
        tag: {arm: {cap: stats(cohort, arm, cap) for cap in CAPS} for arm in ARMS} for tag, cohort in selected.items()}}


def compute(bound, marker):
    plant = bound[0][0]
    rows = []
    for dates, tag, quarters, paths, limits in cases(bound, profiles):
        arms = {}
        for arm in ARMS:
            tape = Tape(quarters, paths[arm], plant)
            result = {key: evaluate_tape(tape, cap, plant) for key, cap in limits[arm].items()}
            low, mid, high = (r["minimum_grid_charge_AC_kWh"] for r in result.values())
            need(low >= mid > 0 == high, "strictly positive cost below the surplus-only minimum")
            arms[arm] = result
        rows.append({"dates": dates, "forcing": tag, "arms": arms})
    return marker | {"source_counts": bound[1]["source_counts"], "rows": rows, "summary": summarize(rows)}


def admit(freeze, pin):
    need(digest(FREEZE) == pin and read(FREEZE) == freeze, "externally pinned grid-charge energy study")
    return {"study": freeze["study"], "freeze_sha256": pin, "exclusive_first_capture": True}


def recorded(marker, pin):
    path = OUT / "study.json"
    need(read(OUT / "first-attempt.json") == marker and digest(path) == pin, "externally pinned first grid-charge outcome")
    return read(path)


def cli(actions=False):
    parser = argparse.ArgumentParser(description=__doc__)
    arguments(parser)
    if actions:
        parser.add_argument("action", choices=("seal", "capture", "replay"))
    parser.add_argument("--freeze-sha256", required=not actions)
    parser.add_argument("--study-sha256", required=not actions)
    return parser.parse_args()


def main():
    args = cli(actions=True)
    bound, freeze = bind(args.thermal_root, args.solar_root)
    if args.action == "seal":
        claim(FREEZE, freeze)
        print(digest(FREEZE))
        return
    marker = admit(freeze, args.freeze_sha256)
    path = OUT / "study.json"
    if args.action == "capture":
        OUT.mkdir()
        claim(OUT / "first-attempt.json", marker)
        claim(path, compute(bound, marker))
    else:
        need(encode(recorded(marker, args.study_sha256)) == encode(compute(bound, marker)), "byte-identical grid-charge energy replay")
    print(digest(path))


if __name__ == "__main__":
    main()
