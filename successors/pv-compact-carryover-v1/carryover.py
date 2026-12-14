"""Exact linear-day stock constraints and a shared service threshold."""

from datetime import date
from fractions import Fraction as Q
from typing import NamedTuple


class Day(NamedTuple):
    prefix: int
    suffix: int
    gain: int
    drawdown: int
    discharge: int


def combine(left, right):
    return Day(max(left.prefix, right.prefix - left.gain),
               max(right.suffix, left.suffix - right.gain),
               left.gain + right.gain,
               max(left.drawdown, right.drawdown, left.suffix + right.prefix),
               max(left.discharge, right.discharge))


def daily(blocks, level, cap, grid):
    result = Day(0, 0, 0, 0, 0)
    for demand, extremes in blocks:
        target = demand * level
        deficits = surplus = discharge = 0
        for generation, count in extremes:
            delta = generation - target
            if delta < 0:
                deficits -= delta * count * grid.efficiency_den
                discharge = max(discharge, -delta)
            else:
                surplus += min(delta, cap) * count * grid.efficiency_num
        result = combine(result, Day(deficits, deficits, surplus - deficits, deficits, discharge))
    return result


def contiguous(labels):
    runs = []
    for label in labels:
        if not runs or (date.fromisoformat(label) - date.fromisoformat(runs[-1][-1])).days != 1:
            runs.append([])
        runs[-1].append(label)
    return runs


def condition(days, runs, cap, capacity, retention, clock):
    if any(day.discharge > cap for day in days.values()):
        return "discharge_power", None
    if any(day.drawdown > capacity for day in days.values()):
        return "within_day_capacity", None
    if clock == "arbitrary_repetition":
        needed = max(day.prefix for day in days.values())
        if any(retention * (capacity - day.suffix) < needed for day in days.values()):
            return "arbitrary_capacity_handoff", None
        if any(retention * (needed + day.gain) < needed for day in days.values()):
            return "arbitrary_replenishment", None
        return None, [Q(needed)]

    openings = []
    for run in runs:
        needed = Q(0)
        for label in reversed(run):
            day = days[label]
            if retention:
                closing = needed / retention
                if closing > capacity - day.suffix:
                    return "observed_carryover", None
                needed = max(Q(day.prefix), closing - day.gain)
            else:
                if needed:
                    return "observed_carryover", None
                needed = Q(day.prefix)
        openings.append(needed)
    return None, openings


def maximize(check, limit):
    low, high = 0, limit
    feasible, blocked = check(low), check(high)
    if feasible[0] is not None:
        raise ValueError("zero delivery remains feasible")
    if blocked[0] is None:
        return high, blocked[1], None
    while high - low > 1:
        mid = (low + high) // 2
        candidate = check(mid)
        if candidate[0] is None:
            low, feasible = mid, candidate
        else:
            high, blocked = mid, candidate
    return low, feasible[1], blocked[0]
