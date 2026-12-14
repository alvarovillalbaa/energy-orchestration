"""Continuous-time DC balance with exact affine arithmetic."""

from fractions import Fraction as Q
from itertools import accumulate


def require(condition, message):
    if not condition:
        raise ValueError(message)


def envelopes(left, right, seconds, rate):
    """Pointwise extremal feasible PV paths for one interval."""
    require(rate > 0 and abs(left - right) <= rate * seconds, "admitted ramp and endpoints")
    turn = (right - left + rate * seconds) / (2 * rate)
    upper = [(t, min(left + rate * t, right + rate * (seconds - t)))
             for t in sorted({Q(0), turn, Q(seconds)})]
    switches = ((left - right + rate * seconds) / (2 * rate),
                left / rate, seconds - right / rate)
    lower = [(t, max(Q(0), left - rate * t, right - rate * (seconds - t)))
             for t in sorted({Q(0), Q(seconds), *(t for t in switches if 0 < t < seconds)})]
    return lower, upper


def mismatch(path, start, forecast, seconds):
    return [(t, watts - start - (forecast - start) * t / seconds) for t, watts in path]


def positive_area(a, b, seconds):
    """Independent primitive for the positive part of an affine power, in Wh."""
    if a == b:
        return max(a, Q(0)) * seconds / 3600
    return (max(b, Q(0)) ** 2 - max(a, Q(0)) ** 2) * seconds / (7200 * (b - a))


def rate_knots(path, charge_efficiency, discharge_efficiency, charge_limit=None):
    """Split the stored-energy derivative at zero and at the optional charge cap."""
    knots = [path[0]]
    expected = 0
    thresholds = (Q(0),) if charge_limit is None else (Q(0), charge_limit)
    for (t0, a), (t1, b) in zip(path, path[1:]):
        dt = t1 - t0
        crosses = sorted(((cut - a) / (b - a), cut) for cut in thresholds if min(a, b) < cut < max(a, b))
        knots.extend((t0 + u * dt, cut) for u, cut in crosses)
        knots.append((t1, b))
        charging = positive_area(a, b, dt)
        if charge_limit is not None:
            charging -= positive_area(a - charge_limit, b - charge_limit, dt)
        expected += charging * charge_efficiency - positive_area(-a, -b, dt) / discharge_efficiency

    rates = []
    for t, power in knots:
        charge = power if charge_limit is None else min(power, charge_limit)
        rate = charge * charge_efficiency if power >= 0 else power / discharge_efficiency
        rates.append((t, rate))
    return rates, expected


def prefixes(paths, seconds, charge_efficiency, discharge_efficiency, charge_limit=None):
    """Enumerate every possible prefix extremum and preserve timed witnesses."""
    points = [(Q(0), Q(0))]
    increments = []
    for i, path in enumerate(paths):
        rates, expected = rate_knots(path, charge_efficiency, discharge_efficiency, charge_limit)
        pieces = [
            (t1 - t0) * (a + b) / 7200 for (t0, a), (t1, b) in zip(rates, rates[1:])
        ]
        require(sum(pieces) == expected, "affine storage energy matches independent primitive")
        increments.append(expected)
        for (local, _), charge in zip(rates[1:], pieces, strict=True):
            points.append((i * seconds + local, points[-1][1] + charge))
    return points, increments


def capture(low, high):
    low_time, trough = min(low, key=lambda p: p[1])
    high_time, crest = max(high, key=lambda p: p[1])
    capacity = crest - trough
    require(all(0 <= e - trough <= capacity for _, e in (*low, *high)),
            "both extremal paths fit the common initial stock and capacity")
    return {"capacity_Wh": capacity, "initial_Wh": -trough,
            "lower_binding_time_s": low_time, "upper_binding_time_s": high_time}


def lossless_knot_bound(low_energies, high_energies):
    return max(accumulate(high_energies, initial=Q(0))) - min(accumulate(low_energies, initial=Q(0)))


def spillage(low):
    """Minimum capacity and initial stock with instantaneous PV curtailment."""
    top_time, top = low[0]
    binding = (top_time, top_time)
    capacity = Q(0)
    for second, energy in low:
        if energy > top:
            top_time, top = second, energy
        if top - energy > capacity:
            capacity, binding = top - energy, (top_time, second)
    initial = -min(energy for _, energy in low)

    # The derivative has fixed sign between consecutive points. A sequential
    # saturating stock update therefore checks the complete greedy trajectory.
    stock = initial
    for (_, a), (_, b) in zip(low, low[1:]):
        stock = min(capacity, stock + (b - a))
        require(0 <= stock <= capacity, "continuous greedy stock remains feasible")
    ledger = dict(low)
    require(0 <= initial <= capacity and ledger[binding[0]] - ledger[binding[1]] == capacity,
            "binding drawdown proves necessary capacity")
    return {"capacity_Wh": capacity, "initial_Wh": initial, "binding_drawdown_s": binding}
