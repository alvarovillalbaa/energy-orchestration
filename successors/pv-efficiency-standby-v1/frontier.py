"""Exact separation of efficiency and standby by attainable stock windows."""

from fractions import Fraction as Q
from math import lcm
from typing import NamedTuple


class Window(NamedTuple):
    start: int
    stop: int
    partial_first: bool
    partial_last: bool


def rectangle(eta, standby):
    a, b = eta
    c, d = standby
    return [(a, c), (b, c), (b, d), (a, d)]


def slack(line, point):
    a, b, c = line
    x, y = point
    return a*x + b*y + c


def clip(polygon, line):
    output = []
    for p, q in zip(polygon, polygon[1:] + polygon[:1], strict=True):
        sp, sq = slack(line, p), slack(line, q)
        if sp >= 0:
            output.append(p)
        if sp * sq < 0:
            f = sp / (sp - sq)
            output.append(tuple(x + f * (y - x) for x, y in zip(p, q, strict=True)))
    return list(dict.fromkeys(output))


def series(blocks, point, power_units):
    e, watts = point
    s = watts * power_units
    scale = lcm(e.denominator, s.denominator)
    e_scaled, s_scaled = int(e * scale), int(s * scale)
    total, negative = [], []
    for block in blocks:
        steps = [(a*e_scaled - d*scale - s_scaled) * n for a, d, n in block]
        total.append(sum(steps))
        negative.append(sum(x for x in steps if x < 0))
    return total, negative, scale


def scan(total, negative, start, stop):
    gain = peak = 0
    peak_at = None
    prefix, drop = (0, Window(start, start, False, False)), (0, Window(start, start, False, False))
    for i in range(start, stop):
        low = gain + negative[i]
        if low < prefix[0]:
            prefix = low, Window(start, i+1, False, True)
        if negative[i] < drop[0]:
            drop = negative[i], Window(i, i+1, True, True)
        if low - peak < drop[0]:
            drop = low - peak, Window(start if peak_at is None else peak_at, i+1, peak_at is not None, True)
        gain += total[i]
        high = gain - negative[i]
        if high > peak:
            peak, peak_at = high, i
    return (gain, Window(start, stop, False, False)), prefix, (
        gain - peak, Window(start if peak_at is None else peak_at, stop, peak_at is not None, False)
    ), drop


def quantities(blocks, windows, point, power_units):
    eta, standby = point
    result = [0, 0, 0]
    for first, stop, partial_first, partial_last in windows:
        for j in range(first, stop):
            partial = (partial_first and j == first) or (partial_last and j == stop-1)
            for charge, discharge, count in blocks[j]:
                if not partial or eta * charge - discharge - standby * power_units < 0:
                    result[0] += charge * count
                    result[1] += discharge * count
                    result[2] += count
    return result


def separate(blocks, runs, days, point, power_units, capacity_units, repeated):
    accum, down, scale = series(blocks, point, power_units)
    stock = capacity_units * scale
    if repeated:
        cohorts = [scan(accum, down, a, b) for a, b in days]
        gain, prefix, suffix, draw = (min(col, key=lambda t: t[0]) for col in zip(*cohorts, strict=True))
        candidates = [(gain[0], "repeated_day_gain", 0, [gain[1]]),
                      (draw[0]+stock, "within_day", capacity_units, [draw[1]]),
                      (suffix[0]+prefix[0]+stock, "arbitrary_handoff", capacity_units, [suffix[1], prefix[1]])]
    else:
        loss, span = min((scan(accum, down, a, b)[3] for a, b in runs), key=lambda t: t[0])
        candidates = [(loss+stock, "chronological_drawdown", capacity_units, [span])]
    value, kind, limit, windows = min(candidates, key=lambda row: row[0])
    if value >= 0:
        return None
    charge, discharge, ticks = quantities(blocks, windows, point, power_units)
    line = [charge, -power_units*ticks, limit-discharge]
    if slack(line, point) * scale != value:
        raise ValueError("window is an exact attainable separator")
    return {"kind": kind, "windows": windows, "line": line, "failed_point": point}


def solve_polygon(eta, standby, locate):
    vertices = rectangle(eta, standby)
    cuts = []
    while vertices:
        failure = next((cut for pt in vertices if (cut := locate(pt)) is not None), None)
        if failure is None:
            break
        cuts.append(failure)
        vertices = clip(vertices, failure["line"])
    return {"vertices": vertices, "cuts": cuts}


def slices(eta, standby, cuts, efficiencies, standby_values):
    lines = [row["line"] for row in cuts]
    max_standby = {}
    for efficiency in efficiencies:
        upper = min((Q(a*efficiency + c, -b) for a, b, c in lines), default=standby[1])
        max_standby[str(efficiency)] = min(standby[1], upper) if upper >= standby[0] else None
    min_efficiency = {}
    for s in standby_values:
        possible = all(b*s + c >= 0 for a, b, c in lines if a == 0)
        lower = max((Q(-b*s - c, a) for a, b, c in lines if a), default=eta[0])
        min_efficiency[str(s)] = max(eta[0], lower) if possible and lower <= eta[1] else None
    return {"max_standby_W": max_standby, "min_efficiency": min_efficiency}
