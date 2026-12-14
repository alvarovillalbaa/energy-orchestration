"""Sharp opening-stock bands for cyclic service with a fixed inventory."""

from typing import NamedTuple


class Envelope(NamedTuple):
    replenishment: int
    drawdown: int
    prefix_deficit: int
    suffix_deficit: int
    discharge: int


def evaluate(blocks, level, power_cap, grid):
    prefix = low = high = drawdown = discharge = 0
    for demand, extremes in blocks:
        target = level * demand
        total = negative = 0
        for generation, count in extremes:
            mismatch = generation - target
            discharge = max(discharge, -mismatch)
            if mismatch < 0:
                increment = mismatch * grid.efficiency_den * count
                negative += increment
            else:
                increment = min(mismatch, power_cap) * grid.efficiency_num * count
            total += increment
        trough = prefix + negative
        drawdown = max(drawdown, high - trough)
        low = min(low, trough)
        prefix += total
        # Last positive increments can come before the intervening boundary.
        high = max(high, prefix - negative)
    return Envelope(prefix, drawdown, -low, high - prefix, discharge)


def limits(facts, power_cap, capacity, opening=None):
    flags = []
    if facts.discharge > power_cap:
        flags.append("discharge_power")
    if facts.replenishment < 0:
        flags.append("daily_replenishment")
    if facts.drawdown > capacity:
        flags.append("ordinary_drawdown")
    low, high = facts.prefix_deficit, capacity - facts.suffix_deficit
    if opening is None:
        if low > high:
            flags.append("empty_opening_band")
    else:
        if opening < low:
            flags.append("opening_stock")
        if opening > high:
            flags.append("closing_headroom")
    return (low, high), flags


def maximum(check, ceiling):
    """Maximize a feasible integer fraction on an already pinned ceiling."""
    if not check(ceiling):
        return ceiling
    low, high = 0, ceiling
    while high - low > 1:
        mid = (low + high) // 2
        if check(mid):
            high = mid
        else:
            low = mid
    return low


def minimum_loss(intersection, ceiling):
    """Find the first loss whose cohort intersection is nonempty."""
    if intersection(0)[0]:
        return 0
    low, high = 0, ceiling
    while high - low > 1:
        mid = (low + high) // 2
        if intersection(mid)[0]:
            high = mid
        else:
            low = mid
    return high
