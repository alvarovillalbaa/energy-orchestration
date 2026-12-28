"""Capture and replay a June-selected partial inventory restoration rule."""

import argparse
from datetime import date, timedelta
from fractions import Fraction as Q
from functools import cache
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import sys
from typing import NamedTuple

from policy import designs, reference, select, terminal


HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("pv-terminal-reserve-v1")
RECEIPT = OWNER / "docs/results/2026/11-25/pv-terminal-reserve-verification.json"
FILES = ("README.md", "protocol.json", "policy.py", "run.py", "audit.py", "tests/test_policy.py")


class Plant(NamedTuple):
    grid: object
    capacity: int
    floor: int
    gate: int
    stride: int
    solver: object
    bounds: object


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def load(path):
    return json.loads(path.read_bytes())


def encode(value):
    return (json.dumps(value, default=str, sort_keys=True, separators=(",", ":")) + "\n").encode()


def name(key):
    return f"{key[0]}@{key[1]}"


def bind(plan):
    require(digest(RECEIPT) == plan["parent_receipt_sha256"], "pinned fixed-reserve owner receipt")
    receipt = load(RECEIPT)
    require(receipt["status"] == "PASS" and all(receipt["source"][k] == plan[k]
            for k in ("producer_version", "projection_sha256")), "accepted EN-01 solar artifact exchange")
    for rel, pin in receipt["files_sha256"].items():
        require(digest(OWNER / rel) == pin, f"unchanged reserve result {rel}")
    for rel, pin in load(PARENT / "freeze.json")["files_sha256"].items():
        require(digest(PARENT / rel) == pin, f"unchanged reserve implementation {rel}")
    spec = importlib.util.spec_from_file_location("bound_terminal_reserve", PARENT / "run.py")
    parent = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(PARENT))
    try:
        spec.loader.exec_module(parent)
    finally:
        sys.path.pop(0)
    parent_plan = load(PARENT / "protocol.json")
    old, config, source, inherited, projection, _ = parent.bind(parent_plan)
    require(digest(projection) == plan["projection_sha256"] and config["recent_complete_days"] == 14,
            "exact source projection and rolling window")
    return parent, old, config, source, inherited, projection, load(PARENT / "results/study.json")


def cohort(bound):
    parent, old, config, source, inherited, projection, baseline = bound
    grid, _ = parent.grid_from(source, inherited)
    tapes, excluded, june, eval_dates = old.assemble(source, inherited, projection, config["evaluation_from"], grid)
    require((excluded, june, eval_dates) == (baseline["excluded"], baseline["june_dates"], baseline["evaluation_dates"])
            and len(june) == 25 and len(eval_dates) == 56, "same admitted and omitted dates as parent")
    return tapes, excluded, june, eval_dates


def make_plant(plan, bound, tapes, cap_W):
    parent, old, config, source, inherited, _, _ = bound
    grid, capacity = parent.grid_from(source, inherited)
    gate = cap_W * grid.power_units_per_W
    reserve = Q(plan["reserve_fraction"]) * capacity
    require(reserve.denominator == 1, "exact deliverable reserve integer")

    @cache
    def bounds(day, fraction):
        return parent.closing_bounds(tapes[day], fraction, gate, capacity, grid.efficiency_num, grid.efficiency_den)

    return Plant(grid, capacity, int(reserve), gate, config["commitment_stride_basis_points"], old, bounds)


def issue(plant, stock, goal, history, need):
    def count(fraction):
        return sum(result.serves(stock, goal)
                   for day in history if (result := plant.bounds(day, fraction)) is not None)

    enough = count(0) >= need
    top = plant.grid.fraction_steps
    chosen = plant.solver.greatest(lambda level: count(level) >= need, top, plant.stride) if enough else 0
    supports = count(chosen)
    rejected = count(chosen + plant.stride) if chosen < top else None
    require((supports >= need) == enough and (rejected is None or rejected < need), "highest commitment or explicit zero fallback")
    return enough, chosen, supports, rejected


def play(plan, tapes, initial_history, dates, plant):
    policies = designs(plan)
    state = dict.fromkeys(policies, 0)
    _, capacity, reserve, gate, _, solver, _ = plant
    unit, gain, use = (plant.grid.energy_units_per_Wh, plant.grid.efficiency_num, plant.grid.efficiency_den)
    recent = list(initial_history)
    last = date.min
    tape = []
    for day in dates:
        now = date.fromisoformat(day)
        adjoining = now - last == timedelta(days=1)
        history = recent[-14:]
        require(len(history) == 14 and all(h < day for h in history), "only completed archive dates enter horizon")
        by_arm = {}
        for key in policies:
            keep, need = key
            carried = state[key]
            opening = carried if adjoining else 0
            goal = terminal(opening, reserve, Q(keep))
            enough, chosen, supports, next_support = issue(plant, opening, goal, history, need)
            outcomes = solver.dispatch(tapes[day], chosen, opening, gate, capacity, gain, use)
            full, ending = outcomes["unmet"] == 0, outcomes["closing"]
            real = plant.bounds(day, chosen)
            require((real is not None and real.serves(opening, reserve)) == (full and ending >= reserve),
                    "actual full service and terminal reserve agree with model feasibility")
            state[key] = ending
            by_arm[name(key)] = {
                "opening_Wh": Q(opening, unit), "selector_terminal_Wh": Q(goal, unit),
                "inventory_at_gap_Wh": Q(0 if adjoining else carried, unit), "training_dates": history,
                "required_historical_support": need, "supported_commitment": enough, "supported_days": supports,
                "next_supported_days": next_support, "committed_basis_points": chosen,
                "energy_Wh": {**{k: Q(v, unit) for k, v in outcomes.items() if k != "curtailed_numerator"},
                              "curtailed_AC": Q(outcomes["curtailed_numerator"] * use, gain * unit)},
                "full_service_and_reserve": full and ending >= reserve,
                "reserve_shortfall_Wh": Q(max(0, reserve - ending), unit),
                "served_and_replenished": full and ending >= opening,
                "full_service_and_exact_closure": full and ending == opening,
            }
        tape.append({"date": day, "continuous_from_previous_day": adjoining, "arms": by_arm})
        recent.append(day)
        last = now
    return tape


def selection(plan, bound, plants, tapes, june, pin):
    parent = bound[0]
    output = {}
    for cap, plant in plants.items():
        rows = play(plan, tapes, june[:14], june[14:], plant)
        totals = {key: parent.summarize(rows, name(key)) for key in designs(plan)}
        winner = select(totals, reference(plan))
        output[cap] = {"selected": name(winner), "summary": {name(k): v for k, v in totals.items()}, "rows": rows}
    return {"freeze_sha256": pin, "history_seed_dates": june[:14], "development_dates": june[14:], "by_power_W": output}


def reconcile(new, previous):
    for row, old in zip(new, previous, strict=True):
        require(row["date"] == old["date"] and row["continuous_from_previous_day"] == old["continuous_from_previous_day"],
                "same evaluation chronology")
        for policy, arm in (("0@13", "reserve_only"), ("1@13", "restore_opening")):
            a, b = row["arms"][policy], old["arms"][arm]
            require(encode(a) == encode({k: b[k] for k in a}), "same sealed endpoint commitment and inventory path")


def evaluation(plan, bound, plants, tapes, june, dates, card, card_pin, pin):
    parent, baseline = bound[0], bound[-1]
    result = {}
    benchmark = name(reference(plan))
    for cap, plant in plants.items():
        rows = play(plan, tapes, june, dates, plant)
        reconcile(rows, baseline["by_power_W"][cap][plan["reserve_fraction"]]["rows"])
        months = {}
        totals = {}
        month_names = sorted({d[:7] for d in dates})
        for key in designs(plan):
            label = name(key)
            totals[label] = parent.summarize(rows, label)
            months[label] = {month: parent.summarize([r for r in rows if r["date"].startswith(month)], label)
                             for month in month_names}
        latest = card["by_power_W"][cap]["selected"]
        counts = {month: months[latest][month]["full_service_and_reserve"] - months[benchmark][month]["full_service_and_reserve"]
                  for month in month_names}
        gain = totals[latest]["delivered_Wh"] - totals[benchmark]["delivered_Wh"]
        result[cap] = {"selected": latest, "reference": benchmark, "selected_minus_reference_delivered_Wh": gain,
                       "selected_minus_reference_passing_days_by_month": counts,
                       "criterion_met": gain > 0 and min(counts.values()) >= 0,
                       "summary": totals, "months": months, "rows": rows}
    primary = result[str(plan["primary_cap_W"])]
    return {"status": "PASS", "version": plan["version"], "freeze_sha256": pin, "selection_sha256": card_pin,
            "evaluation_dates": dates, "endpoint_policy_days_reconciled": len(dates) * len(plants) * 2,
            "primary_criterion_met": primary["criterion_met"], "by_power_W": result}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("freeze", "capture", "replay"))
    parser.add_argument("--freeze-sha256")
    args = parser.parse_args()
    plan = load(HERE / "protocol.json")
    bound = bind(plan)
    freeze = HERE / "freeze.json"
    payload = {"version": plan["version"], "before_first_partial_restoration_selection": True,
               "files_sha256": {path: digest(HERE / path) for path in FILES}}
    if args.action == "freeze":
        with freeze.open("xb") as handle:
            handle.write(encode(payload))
        print(digest(freeze))
        return
    pin = args.freeze_sha256
    require(digest(freeze) == pin and load(freeze) == payload, "external freeze pin and unchanged method")
    output = HERE / "results"
    if args.action == "capture":
        output.mkdir()

    def retain(filename, record):
        path, data = output / filename, encode(record)
        if args.action == "capture":
            with path.open("xb") as handle:
                handle.write(data)
        else:
            require(path.read_bytes() == data, f"byte-identical replay {filename}")
        return digest(path)

    retain("first-attempt.json", {"exclusive": True, "freeze_sha256": pin})
    tapes, excluded, june, dates = cohort(bound)
    plants = {str(cap): make_plant(plan, bound, tapes, cap) for cap in bound[4]["directional_cap_W"]}
    card = selection(plan, bound, plants, tapes, june, pin)
    card_pin = retain("selection.json", card)
    result = evaluation(plan, bound, plants, tapes, june, dates, card, card_pin, pin)
    result["excluded"] = excluded
    print(json.dumps({"status": "PASS", "primary_criterion_met": result["primary_criterion_met"],
                      "study_sha256": retain("study.json", result)}))


if __name__ == "__main__":
    main()
