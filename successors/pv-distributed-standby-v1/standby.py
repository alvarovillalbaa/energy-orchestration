"""Sharp stock bounds after a per-slot or end-of-day auxiliary charge."""

from fractions import Fraction as Q
from typing import NamedTuple


class Envelope(NamedTuple):
    prefix: int
    headroom: int
    gain: int
    drawdown: int
    discharge: int


def envelope(blocks, level, cap, capacity, each, end, numerator, denominator):
    gain = peak = low = drawdown = discharge = 0
    for demand, extremes in blocks:
        target = demand * level
        total = negative = 0
        for value, count in extremes:
            mismatch = value - target
            if mismatch < 0:
                discharge = max(discharge, -mismatch)
                step = mismatch * denominator - each
            else:
                step = min(mismatch, cap) * numerator - each
            mass = count * step
            total += mass
            negative += min(0, mass)
        trough = gain + negative
        low = min(low, trough)
        drawdown = max(drawdown, peak - trough)
        gain += total
        peak = max(peak, gain - negative)
    gain -= end
    return Envelope(-min(low, gain), capacity + gain - peak, gain, max(drawdown, peak - gain), discharge)


def lattice_minimum(high, predicate):
    if not predicate(high):
        return None
    lo = -1
    while high - lo > 1:
        mid = (lo + high) // 2
        if predicate(mid):
            high = mid
        else:
            lo = mid
    return high


def expense(milliwatts, placement, slots, grid):
    units = milliwatts * (grid.power_units_per_W // 1000) * grid.efficiency_den
    if placement == "distributed":
        return units, 0
    if placement == "end_of_day":
        return 0, units * slots
    raise ValueError("unknown standby charge placement")


def measured_day(blocks, powers, start, capacity, cap, grid, each, end):
    stock = low = peak = start
    credit = draw = spill = auxiliary = 0
    stream = iter(powers)
    for block in blocks:
        remaining = block.total
        for _ in range(block.count):
            p = next(stream)
            remaining -= p
            if not block.low <= p <= block.high or block.target - p > cap:
                raise ValueError("generation or discharge outside its frozen envelope")
            extra = p - block.target
            c = min(max(0, extra), cap) * grid.efficiency_num
            d = max(0, -extra) * grid.efficiency_den
            raw = stock + c - d - each
            if raw < 0:
                raise ValueError("negative carried stock on a witnessed day")
            stock = min(capacity, raw)
            credit += c
            draw += d
            auxiliary += each
            spill += raw - stock
            low, peak = min(low, stock), max(peak, stock)
        if remaining:
            raise ValueError("witness preserves each archived PV sum")
    stock -= end
    low = min(low, stock)
    auxiliary += end
    if stock < 0 or next(stream, None) is not None or start + credit != stock + draw + auxiliary + spill:
        raise ValueError("nonnegative settlement and exact stock balance")
    u = grid.energy_units_per_Wh
    return stock, {name: Q(value, u) for name, value in (
        ("opening_Wh", start), ("closing_Wh", stock), ("lowest_Wh", low), ("peak_Wh", peak),
        ("unclipped_charged_Wh", credit), ("delivered_from_stock_Wh", draw),
        ("standby_Wh", auxiliary), ("capacity_spill_Wh", spill))}
