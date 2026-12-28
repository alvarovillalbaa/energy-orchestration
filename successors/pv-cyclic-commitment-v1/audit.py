"""Check the commitment brackets by scanning required stock backward."""

from datetime import date, timedelta
from fractions import Fraction as Q
from functools import cache
import json

from run import HERE, bind, load, parent_module


def changes(tape, level, scale, gate, eta):
    deltas = []
    for supply, target, count in tape:
        assert count == 1
        margin = supply * scale - target * level
        if margin < -gate:
            return None
        deltas.append(margin * eta.denominator if margin < 0 else min(margin, gate) * eta.numerator)
    return deltas


def backwards(deltas, capacity):
    if deltas is None:
        return None
    suffix = required = 0
    headroom = capacity
    for change in reversed(deltas):
        suffix += change
        required = max(0, required - change)
        headroom = min(headroom, capacity + suffix)
        if required > capacity:
            return None
    return (required, headroom) if suffix >= 0 and required <= headroom else None


def compare_ledger(tape, record, max_stock, limit, scale, eta, unit):
    opening = Q(record["opening_Wh"]) * unit
    assert opening.denominator == 1
    stock = opening.numerator
    totals = dict.fromkeys(("requested", "direct", "stock_service", "unmet", "charged", "curtailed_AC"), 0)
    for generation, target, count in tape:
        assert count == 1
        offered = generation * scale * eta.denominator
        requested = target * record["committed_basis_points"] * eta.denominator
        matched = min(offered, requested)
        surplus, deficit = offered - matched, requested - matched
        stock_out = min(stock, deficit, limit * eta.denominator)
        potential = int(min(surplus, limit * eta.denominator) * eta)
        stock_in = min(max_stock - stock, potential)
        stock += stock_in - stock_out
        assert 0 <= stock <= max_stock and (not stock_in or not stock_out)
        totals["requested"] += requested
        totals["direct"] += matched
        totals["stock_service"] += stock_out
        totals["charged"] += stock_in
        totals["unmet"] += deficit - stock_out
        totals["curtailed_AC"] += Q(surplus) - Q(stock_in) / eta
    for key, value in {**totals, "closing": stock}.items():
        assert Q(record["energy_Wh"][key]) == Q(value, unit)
    assert record["served_and_replenished"] == (not totals["unmet"] and stock >= opening)
    assert record["full_service_and_exact_closure"] == (not totals["unmet"] and stock == opening)
    return stock


def verify_power(plan, inherited, input_rows, rows, gate_W):
    eta = Q(inherited["round_trip_efficiency"])
    scale = inherited["fraction_scale"]
    native, period = inherited["native_seconds"], inherited["target_seconds"]
    watt = scale * (period // native) * 1000
    unit = watt * eta.denominator * (3600 // native)
    capacity = int(Q(inherited["usable_stock_Wh"]) * unit)
    gate = gate_W * watt
    months = [day for day in input_rows if day < plan["evaluation_from"]]
    scored = [day for day in input_rows if day >= plan["evaluation_from"]]

    @cache
    def limits(day, level):
        return backwards(changes(input_rows[day], level, scale, gate, eta), capacity)

    def feasible(day, level, stock):
        interval = limits(day, level)
        return interval is not None and interval[0] <= stock <= interval[1]

    actual_stock = {"fixed_june": 0, "trailing_complete_days": 0}
    stride = plan["commitment_stride_basis_points"]
    tests = bins = carried = 0
    recent = list(months)
    prior = date.min
    for day, row in zip(scored, rows, strict=True):
        assert day == row["date"]
        current = date.fromisoformat(day)
        continuous = current - prior == timedelta(days=1)
        assert continuous == row["continuous_from_previous_day"]
        carried += continuous
        parent_level = row["free_opening_oracle_basis_points"]
        assert limits(day, parent_level) is not None and (parent_level == scale or limits(day, parent_level + 1) is None)
        histories = {"fixed_june": months, "trailing_complete_days": recent[-plan["recent_complete_days"]:]}
        for tag, record in row["arms"].items():
            stock = actual_stock[tag] if continuous else 0
            assert Q(record["opening_Wh"]) == Q(stock, unit)
            assert Q(record["inventory_at_gap_Wh"]) == Q(0 if continuous else actual_stock[tag], unit)
            training = histories[tag]
            assert record["training_dates"] == training and all(d < day for d in training)
            level = record["committed_basis_points"]
            supported = sum(feasible(history, level, stock) for history in training)
            need = record["required_historical_support"]
            ratio = Q(plan["historical_support_fraction"])
            assert need - 1 < len(training) * ratio <= need and supported == record["supported_days"] >= need
            if level < scale:
                next_support = sum(feasible(history, level + stride, stock) for history in training)
                assert next_support == record["next_supported_days"] < need
            else:
                assert record["next_supported_days"] is None
            best = record["same_opening_oracle_basis_points"]
            assert feasible(day, best, stock) and (best == scale or not feasible(day, best + 1, stock))
            assert feasible(day, level, stock) == record["served_and_replenished"]
            actual_stock[tag] = compare_ledger(input_rows[day], record, capacity, gate, scale, eta, unit)
            tests += 1
            bins += len(input_rows[day])
        prior = current
        recent.append(day)
    return tests, bins, carried, limits.cache_info().currsize


def main():
    plan = load(HERE / "protocol.json")
    _, inherited, _, _ = bind(plan)
    prior_audit = parent_module("audit.py", "independent_cyclic_source")
    report = load(HERE / "results/study.json")
    bins = inherited["target_seconds"] // inherited["native_seconds"]
    input_rows, exclusions = {}, []
    for day, item in prior_audit.source_days(inherited, bins):
        if isinstance(item, dict):
            exclusions.append(item)
        else:
            history, powers = item
            input_rows[day] = list(prior_audit.exchange(powers, history, "ten_second", bins))
    assert exclusions == report["excluded"]
    assert report["june_dates"] == [d for d in input_rows if d < plan["evaluation_from"]]
    checked = [verify_power(plan, inherited, input_rows, score["rows"], int(gate))
               for gate, score in report["by_power_W"].items()]
    totals = dict(zip(("verified_policy_day_brackets", "independent_dispatch_bins",
                       "continuous_day_links_across_power_cases", "backward_stock_bounds"), map(sum, zip(*checked)), strict=True))
    print(json.dumps({"status": "PASS", **totals}, sort_keys=True))


if __name__ == "__main__":
    main()
