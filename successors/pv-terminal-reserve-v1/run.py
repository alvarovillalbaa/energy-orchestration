"""Freeze and replay delivery commitments with a fixed closing reserve."""

import argparse
from datetime import date, timedelta
from fractions import Fraction as Q
from functools import cache
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import sys

from reserve import closing_bounds


HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("pv-cyclic-commitment-v1")
RECEIPT = OWNER / "docs/results/2026/11-25/pv-cyclic-commitment-verification.json"
FILES = ("README.md", "protocol.json", "reserve.py", "run.py", "audit.py", "tests/test_reserve.py")
ARMS = ("restore_opening", "reserve_only")


def require(ok, label):
    if not ok:
        raise ValueError(label)


def load(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def encode(value):
    return (json.dumps(value, default=str, sort_keys=True, separators=(",", ":")) + "\n").encode()


def module_from(folder, file, name):
    spec = importlib.util.spec_from_file_location(name, folder / file)
    module = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(folder))
    try:
        spec.loader.exec_module(module)
    finally:
        sys.path.pop(0)
    return module


def bind(plan):
    require(digest(RECEIPT) == plan["parent_receipt_sha256"], "pinned commitment receipt")
    receipt = load(RECEIPT)
    require(receipt["status"] == "PASS" and all(receipt["source"][k] == plan[k]
            for k in ("producer_version", "projection_sha256")), "accepted EN-01 artifact exchange")
    for name, pin in receipt["artifacts_sha256"].items():
        require(digest(OWNER / name) == pin, f"unchanged commitment artifact {name}")
    for name, pin in load(PARENT / "freeze.json")["files_sha256"].items():
        require(digest(PARENT / name) == pin, f"unchanged commitment source {name}")
    previous = module_from(PARENT, "run.py", "bound_pv_commitment")
    original = load(PARENT / "protocol.json")
    parent, inherited, projection, _ = previous.bind(original)
    require(digest(projection) == plan["projection_sha256"], "exact ten-second AC projection")
    return previous, original, parent, inherited, projection, load(PARENT / "results/study.json")


def grid_from(source, inherited):
    eta = Q(inherited["round_trip_efficiency"])
    seconds = inherited["native_seconds"]
    grid = source.Grid(inherited["fraction_scale"], inherited["target_seconds"] // seconds, seconds,
                       eta.numerator, eta.denominator)
    capacity = Q(inherited["usable_stock_Wh"]) * grid.energy_units_per_Wh
    require(capacity.denominator == 1, "exact capacity grid")
    return grid, int(capacity)


def summarize(rows, arm):
    records = [row["arms"][arm] for row in rows]
    fields = ("requested", "direct", "stock_service", "unmet", "closing", "curtailed_AC")
    energy = {key: sum(r["energy_Wh"][key] for r in records) for key in fields}
    return {"days": len(records), "full_service": sum(r["energy_Wh"]["unmet"] == 0 for r in records),
            "full_service_and_reserve": sum(r["full_service_and_reserve"] for r in records),
            "reserve_violations": sum(r["reserve_shortfall_Wh"] > 0 for r in records),
            "full_service_and_restored_opening": sum(r["served_and_replenished"] for r in records),
            "mean_closing_Wh": energy["closing"] / len(records),
            "delivered_Wh": energy["direct"] + energy["stock_service"], "scheduled_Wh": energy["requested"],
            "unmet_Wh": energy["unmet"], "curtailed_AC_Wh": energy["curtailed_AC"],
            "reserve_shortfall_Wh": sum(r["reserve_shortfall_Wh"] for r in records),
            "inventory_at_gap_Wh": sum(r["inventory_at_gap_Wh"] for r in records)}


def evaluate_floor(floor, arms, tapes, targets, june, grid, capacity, gate, original, old, bounds):
    stride = original["commitment_stride_basis_points"]
    proportion = Q(original["historical_support_fraction"])
    unit, gain, use = grid.energy_units_per_Wh, grid.efficiency_num, grid.efficiency_den

    def feasible(day, level, stock, terminal):
        result = bounds(day, level)
        return result is not None and result.serves(stock, terminal)

    def best_for(day, stock, terminal):
        if not feasible(day, 0, stock, terminal):
            return None
        return old.greatest(lambda level: feasible(day, level, stock, terminal), grid.fraction_steps, stride)

    stock = dict.fromkeys(arms, 0)
    recent = list(june)
    prior = date.min
    rows = []
    for day in targets:
        now = date.fromisoformat(day)
        keep = now - prior == timedelta(days=1)
        history = recent[-original["recent_complete_days"]:]
        required = -(-len(history) * proportion.numerator // proportion.denominator)
        require(history and all(h < day for h in history), "training days closed before issue")
        pair = {}
        for arm in arms:
            carried = stock[arm]
            opening = carried if keep else 0
            target = max(opening, floor) if arm == "restore_opening" else floor

            def support(level):
                return sum(feasible(h, level, opening, target) for h in history)

            enough = support(0) >= required
            chosen = old.greatest(lambda level: support(level) >= required, grid.fraction_steps, stride) if enough else 0
            found = support(chosen)
            next_found = support(chosen + stride) if chosen < grid.fraction_steps else None
            require((found >= required) == enough and (next_found is None or next_found < required),
                    "highest historically supported percentage or explicit zero fallback")
            energy = old.dispatch(tapes[day], chosen, opening, gate, capacity, gain, use)
            full = energy["unmet"] == 0
            ending = stock[arm] = energy["closing"]
            for terminal in (floor, target):
                require(feasible(day, chosen, opening, terminal) == (full and ending >= terminal), "exact physical stock check")
            free, restored = (best_for(day, opening, value) for value in (floor, max(opening, floor)))
            require(restored is None or (free is not None and free >= restored), "same-opening relaxation cannot reduce maximum")
            discarded_at_gap = Q(0 if keep else carried, unit)
            pair[arm] = {"training_dates": history, "required_historical_support": required,
                         "supported_days": found, "next_supported_days": next_found, "supported_commitment": enough,
                         "committed_basis_points": chosen, "opening_Wh": Q(opening, unit),
                         "selector_terminal_Wh": Q(target, unit), "inventory_at_gap_Wh": discarded_at_gap,
                         "same_opening_reserve_maximum_basis_points": free,
                         "same_opening_restore_maximum_basis_points": restored,
                         "energy_Wh": {**{k: Q(v, unit) for k, v in energy.items() if k != "curtailed_numerator"},
                                       "curtailed_AC": Q(energy["curtailed_numerator"] * use, gain * unit)},
                         "full_service_and_reserve": full and ending >= floor,
                         "reserve_shortfall_Wh": Q(max(0, floor - ending), unit),
                         "served_and_replenished": full and ending >= opening,
                         "full_service_and_exact_closure": full and ending == opening}
        rows.append({"date": day, "continuous_from_previous_day": keep, "arms": pair})
        recent.append(day)
        prior = now
    return rows


def compare_parent(rows, parent):
    keys = ("opening_Wh", "inventory_at_gap_Wh", "training_dates", "required_historical_support", "supported_days",
            "next_supported_days", "committed_basis_points", "energy_Wh", "served_and_replenished", "full_service_and_exact_closure")
    for new, old in zip(rows, parent, strict=True):
        record, earlier = new["arms"]["restore_opening"], old["arms"]["trailing_complete_days"]
        require(new["date"] == old["date"] and new["continuous_from_previous_day"] == old["continuous_from_previous_day"]
                and encode({k: record[k] for k in keys}) == encode({k: earlier[k] for k in keys}),
                "exact historical trailing commitment, stock and delivery parity at zero reserve")


def study(plan, pin, bound):
    old, original, source, inherited, projection, reference = bound
    grid, capacity = grid_from(source, inherited)
    tapes, excluded, june, targets = old.assemble(source, inherited, projection, original["evaluation_from"], grid)
    require(june == reference["june_dates"] and excluded == reference["excluded"], "same admission and missingness as parent")
    output, parity = {}, 0
    for rate in inherited["directional_cap_W"]:
        gate = rate * grid.power_units_per_W

        @cache
        def bounds(day, level):
            return closing_bounds(tapes[day], level, gate, capacity, grid.efficiency_num, grid.efficiency_den)

        control = evaluate_floor(0, ("restore_opening",), tapes, targets, june, grid, capacity, gate, original, old, bounds)
        compare_parent(control, reference["by_power_W"][str(rate)]["rows"])
        parity += len(control)
        cases = {}
        for fraction in plan["reserve_fractions"]:
            floor = Q(fraction) * capacity
            require(floor.denominator == 1, "fixed reserve is exactly representable")
            rows = evaluate_floor(int(floor), ARMS, tapes, targets, june, grid, capacity, gate, original, old, bounds)
            cases[fraction] = {"reserve_Wh": Q(floor, grid.energy_units_per_Wh), "rows": rows,
                               "summary": {arm: summarize(rows, arm) for arm in ARMS}}
        output[str(rate)] = cases
    primary = output[str(plan["primary_directional_cap_W"])][plan["primary_reserve_fraction"]]["summary"]
    restored, flexible = (primary[arm] for arm in ARMS)
    decision = (flexible["delivered_Wh"] > restored["delivered_Wh"]
                and flexible["full_service_and_reserve"] >= restored["full_service_and_reserve"])
    return {"status": "PASS", "version": plan["version"], "freeze_sha256": pin, "june_dates": june, "evaluation_dates": targets,
            "excluded": excluded, "zero_reserve_parent_days_matched": parity, "primary_criterion_met": decision, "by_power_W": output}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("freeze", "capture", "replay"))
    parser.add_argument("--freeze-sha256")
    args = parser.parse_args()
    plan = load(HERE / "protocol.json")
    bound = bind(plan)
    freeze = HERE / "freeze.json"
    payload = {"version": plan["version"], "before_first_terminal_reserve_scoring": True,
               "files_sha256": {name: digest(HERE / name) for name in FILES}}
    if args.action == "freeze":
        with freeze.open("xb") as stream:
            stream.write(encode(payload))
        print(digest(freeze))
        return
    pin = args.freeze_sha256
    require(digest(freeze) == pin and load(freeze) == payload, "external freeze pin and unchanged method")
    output = HERE / "results"
    if args.action == "capture":
        output.mkdir()

    def retain(name, value):
        path, body = output / name, encode(value)
        if args.action == "capture":
            with path.open("xb") as f:
                f.write(body)
        else:
            require(path.read_bytes() == body, f"byte-identical replay {name}")
        return digest(path)

    retain("first-attempt.json", {"exclusive": True, "freeze_sha256": pin})
    report = study(plan, pin, bound)
    print(json.dumps({"status": "PASS", "primary_criterion_met": report["primary_criterion_met"],
                      "study_sha256": retain("study.json", report)}))


if __name__ == "__main__":
    main()
