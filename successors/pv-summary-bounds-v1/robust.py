"""Sharp cyclic feasibility gates under blockwise generation summaries."""

from typing import NamedTuple


class Bounds(NamedTuple):
    replenishment: int
    stock_required: int | None
    discharge: int


def extreme_counts(total, lo, hi, count):
    if count < 1 or not 0 <= lo <= hi or not count * lo <= total <= count * hi:
        raise ValueError("infeasible block summary")
    if lo == hi:
        return ((lo, count),)
    full, residual = divmod(total - count * lo, hi - lo)
    groups = ((lo, count - full - bool(residual)), (lo + residual, bool(residual)), (hi, full))
    return tuple((p, n) for p, n in groups if n)


def circular_deficit(blocks):
    """Find the worst sum over circular paths with independently cut blocks."""
    net = sum(total for total, _ in blocks)
    if net < 0:
        return net, None
    deficit = prefix = 0
    best_start = best_end = None
    for total, negative in blocks:
        next_prefix = prefix + total
        deficit = max(deficit, -negative, total - net - negative)
        if best_start is not None:
            deficit = max(deficit, best_start - prefix - negative,
                          next_prefix - negative - net - best_end)
        start = next_prefix - negative
        end = prefix + negative
        best_start = start if best_start is None else max(best_start, start)
        best_end = end if best_end is None else min(best_end, end)
        prefix = next_prefix
    return net, deficit


def evaluate(blocks, level, power_cap, grid):
    changes = []
    peak = 0
    for demand, extremes in blocks:
        target = demand * level
        total = negative = 0
        for generation, count in extremes:
            delta = generation - target
            peak = max(peak, -delta)
            if delta < 0:
                step = delta * grid.efficiency_den * count
                negative += step
            else:
                step = min(delta, power_cap) * grid.efficiency_num * count
            total += step
        changes.append((total, negative))
    net, need = circular_deficit(changes)
    return Bounds(net, need, peak)


def gates(bounds, power_cap, storage):
    flags = ["discharge_power"] if bounds.discharge > power_cap else []
    if bounds.stock_required is None:
        flags.append("daily_replenishment")
    elif bounds.stock_required > storage:
        flags.append("capacity")
    return flags


def optimize(blocks, power_cap, storage, grid):
    low, high = 0, grid.fraction_steps
    full = evaluate(blocks, high, power_cap, grid)
    if not gates(full, power_cap, storage):
        return high, full, None
    first, last = evaluate(blocks, low, power_cap, grid), full
    while high - low > 1:
        mid = (low + high) // 2
        bounds = evaluate(blocks, mid, power_cap, grid)
        if gates(bounds, power_cap, storage):
            high, last = mid, bounds
        else:
            low, first = mid, bounds
    return low, first, last
