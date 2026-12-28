"""Exact supporting slopes for two concave delivery curves."""

from fractions import Fraction as Q
from math import ceil, floor, lcm
from typing import NamedTuple


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


class Tape(NamedTuple):
    direct: int
    transfers: tuple
    capacity: int
    wh_scale: int


def compile_tape(samples, targets, capacity, power_w):
    units = lcm(2, *(value.denominator for value in targets))
    limit = power_w * 1000 * units
    direct = 0
    transfers = []
    for window, level in zip(samples, targets, strict=True):
        target = level.numerator * (units // level.denominator)
        for reading in window:
            generation = reading * units
            direct += min(generation, target)
            difference = min(limit, max(-limit, generation - target))
            if difference:
                transfers.append(difference)
    wh_scale = 360_000 * units
    exact_capacity = capacity * wh_scale
    require(exact_capacity.denominator == 1, "exact deliverable capacity in energy units")
    return Tape(direct, tuple(transfers), exact_capacity.numerator, wh_scale)


def point(tape, efficiency):
    p, q = efficiency.numerator, efficiency.denominator
    capacity = tape.capacity * q
    used = potential = slope_used = slope_potential = 0
    for flow in tape.transfers:
        if flow > 0:
            potential, slope_potential = min((used + capacity, slope_used),
                                             (potential + p * flow, slope_potential + flow))
        else:
            used, slope_used = min((used - q * flow, slope_used), (potential, slope_potential))
    return Q(tape.direct * q + used, tape.wh_scale * q), Q(slope_used, tape.wh_scale)


def stock_witness(tape, efficiency):
    p, q = efficiency.numerator, efficiency.denominator
    capacity = tape.capacity * q
    stock = recovered = 0
    for flow in tape.transfers:
        if flow > 0:
            stock = min(capacity, stock + flow * p)
        else:
            served = min(stock, -flow * q)
            recovered += served
            stock -= served
    return Q(tape.direct * q + recovered, tape.wh_scale * q)


def interval_sum(values, ticks):
    return (Q(sum(floor(x * ticks) for x in values), ticks),
            Q(sum(ceil(x * ticks) for x in values), ticks))


def upper_margin(left, right, upper_a, upper_b, lower_a, lower_b):
    """Maximum of the upper curve's two supporting lines minus a chord."""
    width = right - left
    left_high, left_slope = upper_a["value"][1], upper_a["slope"][1]
    right_high, right_slope = upper_b["value"][1], upper_b["slope"][0]
    low_start, low_end = lower_a["value"][0], lower_b["value"][0]
    offsets = [Q(0), width]
    if left_slope != right_slope:
        intersection = (right_high - width * right_slope - left_high) / (left_slope - right_slope)
        if 0 < intersection < width:
            offsets.append(intersection)
    return max((min(left_high + t * left_slope, right_high + (t - width) * right_slope)
                - (low_start + t * (low_end - low_start) / width), left + t) for t in offsets)


def bounds(left, right, a, b):
    high, at_high = upper_margin(left, right, a["matched"], b["matched"], a["mean"], b["mean"])
    neg_low, at_low = upper_margin(left, right, a["mean"], b["mean"], a["matched"], b["matched"])
    low = -neg_low
    require(low <= high, "consistent directed contrast enclosure")
    return {"interval": [left, right], "difference_Wh": [low, high],
            "outer_bound_locations": [at_low, at_high]}
