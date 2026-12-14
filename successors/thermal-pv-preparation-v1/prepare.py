"""Reach an exact battery opening target using a preceding day."""

from itertools import groupby
from operator import itemgetter

from grid_cap import change


def capacities(tape, cap, plant, target, service_capacity):
    """Least combined capacity for each possible start, or None if unbounded."""
    reserve = target
    capacity = max(target, service_capacity, plant.opening)
    result = [None] * (len(tape) + 1)
    if reserve <= plant.opening:
        result[-1] = capacity
    for slot in range(len(tape) - 1, -1, -1):
        power = tape[slot]
        if power - cap > plant.discharge:
            break
        reserve = max(0, reserve - change(power, cap, plant))
        capacity = max(capacity, reserve)
        if reserve <= plant.opening:
            result[slot] = capacity
    return result


def ranges(values):
    for capacity, segment in groupby(enumerate(values), key=itemgetter(1)):
        start = end = next(segment)[0]
        for end, _ in segment:
            pass
        yield [start, end, capacity]


def starts(values, cap=None):
    return [i for i, value in enumerate(values) if value is not None and (cap is None or value <= cap)]
