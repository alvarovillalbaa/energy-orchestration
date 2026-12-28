"""Exactly balance historical blocks and certify carried inventory."""

from fractions import Fraction
from itertools import accumulate
from math import lcm

from inputs import require


POWER_SCALE = lcm(30, *(81 * 30 + 19 * lower for lower in range(31)))
TICKS_PER_WH = 32_400_000 * POWER_SCALE
ARMS = ("last_sample", "previous_mean", "loss_balanced")


def balanced(past):
    """Unique constant level that gives zero modeled drift on the past bins."""
    ordered = sorted(past)
    total = sum(ordered)
    below = 0
    for k in range(len(ordered) + 1):
        n = 81 * total + 19 * below
        d = 81 * len(ordered) + 19 * k
        if (k == 0 or d * ordered[k - 1] <= n) and (k == len(ordered) or n <= d * ordered[k]):
            return Fraction(n, d)
        below += ordered[k]
    raise ValueError("No efficiency-balanced root")


def lossy(delta):
    return 81 * max(0, delta) - 100 * max(0, -delta)


def setpoints(past):
    center = balanced(past)
    require(min(past) <= center <= Fraction(sum(past), 30) <= max(past),
            "root is in the historical support and no higher than mean")
    n, d = center.numerator, center.denominator
    require(POWER_SCALE % d == 0 and sum(lossy(d * p - n) for p in past) == 0,
            "independent historical root residual")
    return past[-1] * POWER_SCALE, sum(past) * (POWER_SCALE // 30), n * (POWER_SCALE // d)


def admissible_initial(increments, capacity):
    """Back-propagate all feasible stock at each bin boundary."""
    lo, hi = 0, capacity
    for delta in reversed(increments):
        lo, hi = max(0, lo - delta), min(capacity, hi - delta)
        if lo > hi:
            return None
    return lo, hi


def requirement(windows, powers, with_losses):
    traces = [[p * POWER_SCALE - s for p in row.target] for row, s in zip(windows, powers, strict=True)]
    charge = max(0, max(max(trace) for trace in traces))
    discharge = max(0, max(-min(trace) for trace in traces))
    imbalance = [
        [lossy(p) if with_losses else 90 * p for p in trace]
        for trace in traces
    ]
    independent_max = 0
    for window in imbalance:
        prefix = list(accumulate(window, initial=0))
        independent_max = max(independent_max, max(prefix) - min(prefix))
    values = [delta for window in imbalance for delta in window]
    prefix = list(accumulate(values, initial=0))
    lo, hi = min(prefix), max(prefix)
    capacity = hi - lo
    require(independent_max <= capacity, "window-reset capacity gives a lower bound")
    require(admissible_initial(values, capacity) == (-lo, -lo), "unique minimal-capacity stock witness")
    require(capacity == 0 or admissible_initial(values, capacity - 1) is None, "strictly smaller capacity fails")
    loss = 0
    if with_losses:
        loss = sum(9 * max(0, p) + 10 * max(0, -p) for trace in traces for p in trace)
    bus = 90 * sum(map(sum, traces))
    require(prefix[-1] == bus - loss, "net stock closes on bus balance minus directional losses")
    return {
        "capacity_Wh": Fraction(capacity, TICKS_PER_WH),
        "largest_window_reset_capacity_Wh": Fraction(independent_max, TICKS_PER_WH),
        "carry_increase_Wh": Fraction(capacity - independent_max, TICKS_PER_WH),
        "opening_Wh_at_minimum_capacity": Fraction(-lo, TICKS_PER_WH),
        "terminal_change_Wh": Fraction(prefix[-1], TICKS_PER_WH),
        "net_bus_Wh": Fraction(bus, TICKS_PER_WH),
        "conversion_loss_Wh": Fraction(loss, TICKS_PER_WH),
        "scheduled_ac_Wh": Fraction(30 * sum(powers) * 90, TICKS_PER_WH),
        "charge_W": Fraction(charge, 1000 * POWER_SCALE),
        "discharge_W": Fraction(discharge, 1000 * POWER_SCALE),
        "low_prefix_bin": prefix.index(lo), "high_prefix_bin": prefix.index(hi),
    }
