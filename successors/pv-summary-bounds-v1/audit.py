"""Independently enumerate circular interval endpoints and rebuild extremal traces."""

from fractions import Fraction as Q
import importlib.util
from itertools import accumulate
import json

from study import HERE, PARENT, bind, load, require


def extreme_tapes(values, history, bins, cap, use_extrema):
    target = sum(history)
    tape = []
    for start in range(0, len(values), bins):
        block = values[start:start + bins]
        lo, hi = (min(block), max(block)) if use_extrema else (0, cap)
        remaining = sum(block)
        levels = []
        for slots in range(bins - 1, -1, -1):
            # Each chosen entry leaves at least the lower bound in all remaining slots.
            value = min(hi, remaining - slots * lo)
            levels.append(value)
            remaining -= value
        require(not remaining and levels[-1] >= lo and levels[0] <= hi, "feasible independent extreme profile")
        tape.append((target, levels))
        target = sum(block)
    return tape


def limits(tape, level, cap, grid, backward):
    peak = 0
    steps = []
    prefix = [0]
    negative = []
    for demand, powers in tape:
        mismatch = [p * grid.fraction_steps * grid.bins - level * demand for p in powers]
        change = [min(x, cap) * grid.efficiency_num if x >= 0 else x * grid.efficiency_den for x in mismatch]
        peak = max(peak, -min(mismatch))
        steps.append(change)
        prefix.append(prefix[-1] + sum(change))
        negative.append(sum(x for x in change if x < 0))
    net = prefix[-1]
    if net < 0:
        require(sum(sum(values) for values in steps) == net, "attaining net shortfall")
        return (net, None, peak), False

    count = len(steps)
    doubled = list(accumulate([sum(step) for step in steps] * 2, initial=0))
    least = 0
    witness = None
    for i in range(count):
        inside = negative[i]
        wrap = inside + net - sum(steps[i])
        if min(inside, wrap) < least:
            least = min(inside, wrap)
            witness = (i, i, wrap < inside)
        base = inside - doubled[i + 1]
        for j in range(i + 1, i + count):
            value = base + doubled[j] + negative[j % count]
            if value < least:
                least = value
                witness = (i, j % count, False)

    if witness is not None:
        start, end, wrap = witness
        if start != end:
            steps[start].sort(reverse=True)
            steps[end].sort()
        elif wrap:
            steps[start].sort()
    realized = backward([x for row in steps for x in row])
    require(realized == -least, "attaining circular deficit on an explicit power trace")
    return (net, -least, peak), True


def main():
    plan = load(HERE / "protocol.json")
    result = load(HERE / "results/study.json")
    spec, grid, projection, _, baseline = bind(plan)
    loader = importlib.util.spec_from_file_location("parent_cyclic_audit", PARENT / "audit.py")
    parent = importlib.util.module_from_spec(loader)
    loader.loader.exec_module(parent)
    require(parent.PROJECTION == projection, "independent raw source locator")
    cases = witnesses = 0
    exclusions = []
    stock = Q(spec["usable_stock_Wh"]) * grid.energy_units_per_Wh
    actual = {gate: {r["date"]: r for r in block["rows"]} for gate, block in result["by_power_W"].items()}
    previous = {gate: {r["date"]: r for r in block["rows"]} for gate, block in baseline["by_power_W"].items()}
    for day, item in parent.source_days(spec, grid.bins):
        if isinstance(item, dict):
            exclusions.append(item)
            continue
        history, values = item
        for arm, use_extrema in (("mean_only", False), ("mean_and_extrema", True)):
            tape = extreme_tapes(values, history, grid.bins, plan["generation_ceiling_W"] * 1000, use_extrema)
            for gate, rows in actual.items():
                row = rows[day]
                require(previous[gate][day]["ten_second"]["maximum_basis_points"] == row["measured_trace_basis_points"] and
                        previous[gate][day]["energy_preserving_five_minute"]["maximum_basis_points"] == row["attainable_ceiling_basis_points"],
                        "same measured and constant endpoints")
                cap = int(gate) * grid.power_units_per_W
                entry = row[arm]
                basis = entry["guaranteed_basis_points"]
                require((entry["next"] is None) == (basis == grid.fraction_steps), "inspect both endpoints unless full")
                for key, level in (("at_floor", basis), ("next", basis + 1)):
                    if entry[key] is None:
                        continue
                    (net, capacity, peak), verified = limits(tape, level, cap, grid, parent.backward_need)
                    flags = ["discharge_power"] if peak > cap else []
                    if capacity is None:
                        flags.append("daily_replenishment")
                    elif capacity > stock:
                        flags.append("capacity")
                    expect = {"minimum_daily_replenishment_Wh": str(Q(net, grid.energy_units_per_Wh)),
                              "max_required_stock_Wh": None if capacity is None else str(Q(capacity, grid.energy_units_per_Wh)),
                              "maximum_peak_discharge_W": str(Q(peak, grid.power_units_per_W)), "blocked_by": flags}
                    require(expect == entry[key] and bool(flags) == (key == "next"), "sharp floor and blocked successor")
                    cases += 1
                    witnesses += verified
    require(exclusions == result["excluded"], "same date and missing histories")
    print(json.dumps({"status": "PASS", "endpoint_checks": cases, "attaining_cyclic_profiles": witnesses,
                      "exclusions": len(exclusions)}))


if __name__ == "__main__":
    main()
