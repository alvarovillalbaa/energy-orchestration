"""Audit stock bands using backward block requirements and explicit cyclic dispatch."""

from fractions import Fraction as Q
from functools import cache
import importlib.util
from itertools import accumulate, chain
import json

from study import HERE, bind, load, require


def tapes(powers, history, count, ceiling, measured_bounds):
    demand = sum(history)
    cards = []
    for i in range(0, len(powers), count):
        window = powers[i:i + count]
        budget = sum(window)
        lower, upper = (min(window), max(window)) if measured_bounds else (0, ceiling)
        remainder = budget
        band = []
        for later in range(count - 1, -1, -1):
            value = min(upper, remainder - lower * later)
            band.append(value)
            remainder -= value
        require(not remainder and lower <= band[-1] <= band[0] <= upper, "attaining extreme source tape")
        cards.append((demand, band))
        demand = budget
    return cards


def increments(tape, level, cap, grid):
    unit = grid.fraction_steps * grid.bins
    peak, blocks = 0, []
    for target, levels in tape:
        mismatches = [p * unit - target * level for p in levels]
        peak = max(peak, -min(mismatches))
        blocks.append([grid.efficiency_den * x if x < 0 else grid.efficiency_num * min(cap, x) for x in mismatches])
    return peak, blocks


def measures(blocks, capacity):
    # Blocks are highest to lowest. Opposite orders attain the boundary losses.
    prefix = -min(accumulate(chain.from_iterable(reversed(row) for row in blocks), initial=0))
    suffix = -min(accumulate(chain.from_iterable(reversed(row) for row in reversed(blocks)), initial=0))
    continued = ordinary = total = 0
    for row in reversed(blocks):
        local = -sum(x for x in row if x < 0)
        change = sum(row)
        total += change
        ordinary = max(ordinary, continued + local)
        continued = max(local, continued - change)
    require(continued == prefix, "backward and explicit prefix agree")
    return total, ordinary, prefix, capacity - suffix


def exact_cycle(changes, opening, capacity):
    needed = [opening]
    for change in reversed(changes):
        needed.append(max(0, needed[-1] - change))
    if needed[-1] > opening or max(needed) > capacity:
        return False
    stock = opening
    for change, minimum in zip(changes, reversed(needed[:-1]), strict=True):
        after_discharge = stock + min(0, change)
        after = max(after_discharge, minimum)
        require(0 <= after <= min(capacity, stock + change), "explicit battery ledger")
        require(change >= 0 or after == after_discharge, "mandatory discharge supplied exactly")
        stock = after
    require(stock == opening, "explicit dispatch closes exactly at opening")
    return True


def validate_summaries(card, expected_fractions):
    rows = card["rows"]
    summary = card["summary"]
    base = [row["adjustable_basis_points"] for row in rows]
    require(Q(summary["parent_mean_basis_points"]) == Q(sum(base), len(base)), "inherited mean")
    for label in ("common_per_day", *expected_fractions):
        levels = [row[label] if label == "common_per_day" else row["fixed"][label] for row in rows]
        losses = [a - b["basis_points"] for a, b in zip(base, levels, strict=True)]
        require(min(losses) >= 0 and sum(l > 0 for l in losses) == summary[label]["days_below_parent"] and
                max(losses) == summary[label]["maximum_loss_basis_points"] and
                Q(sum(x["basis_points"] for x in levels), len(rows)) == Q(summary[label]["mean_basis_points"]),
                "independent daily-loss summary")


def main():
    cfg = load(HERE / "protocol.json")
    inherited, _, source, parent = bind(cfg)
    spec, grid, projection, _, _ = source
    result = load(HERE / "results/study.json")
    audit_path = HERE.with_name("pv-cyclic-resolution-v1") / "audit.py"
    loader = importlib.util.spec_from_file_location("cyclic_source_audit", audit_path)
    raw = importlib.util.module_from_spec(loader)
    loader.loader.exec_module(raw)
    require(raw.PROJECTION == projection, "independent parser uses the pinned producer")
    inputs, exclusions = {}, []
    for day, item in raw.source_days(spec, grid.bins):
        if isinstance(item, dict):
            exclusions.append(item)
        else:
            history, values = item
            for arm in ("mean_only", "mean_and_extrema"):
                inputs[day, arm] = tapes(values, history, grid.bins, inherited["generation_ceiling_W"] * 1000, arm == "mean_and_extrema")
    require(exclusions == result["excluded"], "all excluded data accounted for")
    count = witness = cohort_checks = 0
    unit = grid.energy_units_per_Wh
    stock = int(Q(spec["usable_stock_Wh"]) * unit)
    for gate, arms in result["by_power_W"].items():
        cap = int(gate) * grid.power_units_per_W
        reference = {r["date"]: r for r in parent["by_power_W"][gate]["rows"]}
        for arm, card in arms.items():
            validate_summaries(card, cfg["fixed_opening_capacity_fractions"])
            cohort = card["cohort"]
            loss = cohort["minimum_worst_loss_basis_points"]
            cohort_bounds = {loss: []}
            if loss:
                cohort_bounds[loss - 1] = []
            require(list(reference) == [r["date"] for r in card["rows"]], "identical native dates")
            for row in card["rows"]:
                day, base = row["date"], row["adjustable_basis_points"]
                require(base == reference[day][arm]["guaranteed_basis_points"], "pinned per-profile optimum")
                tape = inputs[day, arm]

                @cache
                def inspect(level):
                    peak, changes = increments(tape, level, cap, grid)
                    net, ordinary, low, high = measures(changes, stock)
                    flags = [k for k, blocked in (("discharge_power", peak > cap), ("daily_replenishment", net < 0),
                                                  ("ordinary_drawdown", ordinary > stock)) if blocked]
                    return peak, net, ordinary, low, high, flags, changes

                for choice, pair in ((None, row["common_per_day"]), *row["fixed"].items()):
                    level = pair["basis_points"]
                    start = Q(choice) * stock if choice is not None else None
                    require(start is None or start.denominator == 1, "fixed stock lies on the audit energy grid")
                    require((pair["next"] is None) == (level == grid.fraction_steps), "adjacent bracket endpoint")
                    for name, i in (("feasible", level), ("next", level + 1)):
                        saved = pair[name]
                        if saved is None:
                            continue
                        peak, net, ordinary, lo, hi, common, changes = inspect(i)
                        flags = common.copy()
                        if start is None and lo > hi:
                            flags.append("empty_opening_band")
                        if start is not None and start < lo:
                            flags.append("opening_stock")
                        if start is not None and start > hi:
                            flags.append("closing_headroom")
                        expected = {"opening_band_Wh": [str(Q(x, unit)) for x in (lo, hi)], "blocked_by": flags,
                                    "minimum_daily_replenishment_Wh": str(Q(net, unit)),
                                    "worst_drawdown_Wh": str(Q(ordinary, unit)),
                                    "maximum_peak_discharge_W": str(Q(peak, grid.power_units_per_W))}
                        require(saved == expected and bool(flags) == (name == "next"), "independent exact bracket")
                        count += 1
                        if name == "feasible":
                            lower, upper = (lo, hi) if start is None else (int(start), int(start))
                            forward = list(chain.from_iterable(reversed(b) for b in changes))
                            backward = list(chain.from_iterable(changes))
                            require(exact_cycle(forward, lower, stock) and exact_cycle(backward, upper, stock),
                                    "explicit closure on both boundary-extremal traces")
                            witness += 2
                for cost, records in cohort_bounds.items():
                    _, _, _, lo, hi, flags, _ = inspect(max(0, base - cost))
                    records.append((day, lo, hi, flags + (["empty_opening_band"] if hi < lo else [])))
            for cost, records in cohort_bounds.items():
                lo, hi = max(v[1] for v in records), min(v[2] for v in records)
                bad = {v[0]: v[3] for v in records if v[3]}
                actual = {"max_lower_Wh": str(Q(lo, unit)), "min_upper_Wh": str(Q(hi, unit)),
                          "max_lower_dates": [r[0] for r in records if r[1] == lo],
                          "min_upper_dates": [r[0] for r in records if r[2] == hi], "blocked_dates": bad}
                require(actual == cohort["intersection" if cost == loss else "one_less_loss"] and
                        (not bad and lo <= hi) == (cost == loss), "independent cohort intersection and optimum")
                cohort_checks += 1
    print(json.dumps({"status": "PASS", "endpoint_checks": count, "explicit_exact_closures": witness,
                      "cohort_intersections": cohort_checks, "exclusions": len(exclusions)}))


if __name__ == "__main__":
    main()
