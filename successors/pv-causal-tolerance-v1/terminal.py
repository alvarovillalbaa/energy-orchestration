"""Exact shortfall and surplus tolerance with a prescribed opening stock."""

from fractions import Fraction as Q
from typing import NamedTuple

from viability import increment, remaining


class Support(NamedTuple):
    initial_floor: int
    terminal_ceiling: int
    terminal_floor: int
    terminal_width: int


def combine(day_support):
    return Support(max(d.initial_floor for d in day_support), min(d.terminal_ceiling for d in day_support),
                   max(d.terminal_floor for d in day_support), max(d.terminal_width for d in day_support))


def frontier(support, capacity):
    a, h, e, g = support
    floor, ceiling = max(e, g), min(h, capacity - g)
    return max(0, a - ceiling), max(g, floor - ceiling)


def opening_band(support, capacity, shortfall, surplus):
    a, h, e, g = support
    lo, hi = max(a, e - surplus, g - surplus), min(capacity, h + shortfall, capacity - g + shortfall)
    return (lo, hi) if shortfall + surplus >= g and lo <= hi else None


def modes(support, capacity):
    minimum_short, needed_total = frontier(support, capacity)
    r = max(minimum_short, (needed_total + 1) // 2)
    out = {}
    for name, allowances in (("symmetric", (r, r)), ("shortfall_only", (max(minimum_short, needed_total), 0)),
                             ("surplus_only", None if minimum_short else (0, needed_total))):
        if allowances is None:
            out[name] = None
            continue
        band = opening_band(support, capacity, *allowances)
        if band is None:
            raise ValueError("frontier and band must agree")
        out[name] = {"allowance_units": allowances, "opening_band_units": band}
    return out


def replay(blocks, powers, tails, opening, allowance, capacity, cap, grid):
    stock = low = high = opening
    shortfall, surplus = allowance
    terminal_min, terminal_max = max(0, opening - shortfall), min(capacity, opening + surplus)
    withdrawn = charged = discarded = 0
    actual = iter(powers)
    for i, block in enumerate(blocks):
        budget = block.total
        for n in range(block.count - 1, -1, -1):
            power = next(actual)
            budget -= power
            if not block.low <= power <= block.high or not n * block.low <= budget <= n * block.high:
                raise ValueError("observation must fit the block summary")
            a = increment(power, block.target, cap, grid)
            f = remaining(block, n, budget, tails[i + 1], cap, grid)
            lo = max(f.prefix, terminal_min - f.total)
            hi = min(capacity, terminal_max + f.depletion)
            successor = stock + a if a < 0 else max(stock, lo)
            if block.target - power > cap or not lo <= successor <= hi or successor > stock + a:
                raise ValueError("policy left the terminal-tolerant viability band")
            withdrawn += max(0, stock - successor)
            charged += max(0, successor - stock)
            discarded += max(0, power - block.target) * grid.efficiency_num - max(0, successor - stock)
            stock = successor
            low, high = min(low, stock), max(high, stock)
    if next(actual, None) is not None or not terminal_min <= stock <= terminal_max or stock - opening != charged - withdrawn:
        raise ValueError("terminal interval and stock ledger must close")
    u = grid.energy_units_per_Wh
    return {"opening_Wh": Q(opening, u), "closing_Wh": Q(stock, u), "least_stock_Wh": Q(low, u), "peak_stock_Wh": Q(high, u),
            "charged_Wh": Q(charged, u), "withdrawn_Wh": Q(withdrawn, u),
            "curtailed_ac_Wh": Q(discarded * grid.efficiency_den, u * grid.efficiency_num)}
