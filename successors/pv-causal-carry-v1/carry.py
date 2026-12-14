"""Exact lower inventory propagation and causal maximum-charge replay."""

from datetime import date
from fractions import Fraction as Q
from typing import NamedTuple

from viability import increment


class Stock(NamedTuple):
    prefix: int
    headroom: int
    gain: int


def consecutive(ids):
    groups = []
    for name in ids:
        if not groups or (date.fromisoformat(name) - date.fromisoformat(groups[-1][-1])).days != 1:
            groups.append([])
        groups[-1].append(name)
    return groups


def chronological(days, runs):
    reserve = {}
    failures = []
    for run in runs:
        required = 0
        for name in reversed(run):
            fact = days[name]
            if required > fact.headroom:
                failures.append({"date": name, "needed_terminal_units": required, "reachable_terminal_floor_units": fact.headroom})
            before = max(fact.prefix, required - fact.gain)
            reserve[name] = (before, required)
            required = before
    return reserve, sorted(failures, key=lambda row: row["date"])


def invariant(days):
    prefix = max(f.prefix for f in days.values())
    headroom = min(f.headroom for f in days.values())
    return {
        "required_opening_units": prefix,
        "lowest_reachable_terminal_floor_units": headroom,
        "opening_dates": [d for d, f in days.items() if f.prefix == prefix],
        "terminal_dates": [d for d, f in days.items() if f.headroom == headroom],
        "feasible": prefix <= headroom,
    }


def least_reduction(ceiling, feasible):
    if feasible(0):
        return 0
    lo, hi = 0, ceiling
    if not feasible(hi):
        raise ValueError("zero service must be feasible")
    while hi - lo > 1:
        midpoint = (lo + hi) // 2
        if feasible(midpoint):
            hi = midpoint
        else:
            lo = midpoint
    return hi


def replay(blocks, powers, stock, capacity, cap, grid):
    start = low = high = stock
    draw = credit = curtailed = 0
    trace = iter(powers)
    for block in blocks:
        remaining = block.total
        for n in range(block.count - 1, -1, -1):
            y = next(trace)
            remaining -= y
            if not block.low <= y <= block.high or not n * block.low <= remaining <= n * block.high:
                raise ValueError("revealed generation must fit the archived summary")
            if block.target - y > cap:
                raise ValueError("converter cannot serve this commitment")
            possible = increment(y, block.target, cap, grid)
            following = min(capacity, stock + possible)
            if following < 0:
                raise ValueError("maximum charge policy cannot serve the commitment")
            used = max(0, following - stock)
            credit += used
            draw += max(0, stock - following)
            curtailed += max(0, y - block.target) * grid.efficiency_num - used
            stock = following
            low, high = min(low, stock), max(high, stock)
    if next(trace, None) is not None or stock + draw != start + credit:
        raise ValueError("stock and exact timeline must close")
    unit = grid.energy_units_per_Wh
    result = {"opening_Wh": Q(start, unit), "closing_Wh": Q(stock, unit), "lowest_Wh": Q(low, unit), "peak_Wh": Q(high, unit),
              "charged_Wh": Q(credit, unit), "withdrawn_Wh": Q(draw, unit),
              "curtailed_ac_Wh": Q(curtailed * grid.efficiency_den, unit * grid.efficiency_num)}
    return stock, result
