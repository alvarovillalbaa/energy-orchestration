"""Exact retained-stock reserves and efficiency separators."""

from dataclasses import dataclass
from fractions import Fraction as Q

from frontier import quantities, scan, series


@dataclass(frozen=True)
class Expression:
    value: Q
    terms: tuple = ()

    def __add__(self, other):
        return Expression(self.value + other.value, self.terms + other.terms)

    def scale(self, coefficient):
        return Expression(coefficient * self.value, tuple((coefficient * k, window) for k, window in self.terms))


def daily(tape, spans, efficiency, standby, unit):
    totals, down, scale = series(tape, (efficiency, standby), unit)
    days = []
    for a, b in spans:
        gain, prefix, suffix, draw = scan(totals, down, a, b)
        days.append(tuple(Expression(Q(value, scale), ((Q(1), window),))
                          for value, window in (gain, prefix, suffix, draw)))
    return days


def condition(days, runs, capacity, retention, repeated):
    cap = Expression(capacity)
    draw = min((d for _, _, _, d in days), key=lambda item: item.value)
    check = cap + draw
    if check.value < 0:
        return ("within_day", check, capacity), None

    if repeated:
        prefix = min((p for _, p, _, _ in days), key=lambda item: item.value)
        suffix = min((s for _, _, s, _ in days), key=lambda item: item.value)
        net = min((g for g, _, _, _ in days), key=lambda item: item.value)
        handoff = (cap + suffix).scale(retention) + prefix
        if handoff.value < 0:
            return ("arbitrary_capacity_handoff", handoff, capacity * retention), None
        replenish = prefix.scale(1 - retention) + net.scale(retention)
        if replenish.value < 0:
            return ("arbitrary_replenishment", replenish, Q(0)), None
        return None, [-prefix.value]

    openings = []
    for a, b in runs:
        reserve = Expression(Q(0))
        for net, prefix, suffix, _ in reversed(days[a:b]):
            required = reserve.scale(1 / retention)
            slack = cap + suffix + required.scale(-1)
            if slack.value < 0:
                return ("observed_capacity_handoff", slack, capacity), None
            reserve = max(prefix.scale(-1), required + net.scale(-1), key=lambda item: item.value)
        openings.append(reserve.value)
    return None, openings


def efficiency_boundary(metrics, tape, runs, capacity, retention, standby, unit, limits, repeated):
    lower, upper = limits
    tested = 0
    while lower <= upper:
        tested += 1
        failure, openings = condition(metrics(lower), runs, capacity, retention, repeated)
        if failure is None:
            return {"minimum": lower, "opening_power_slot_units": openings, "evaluations": tested}
        _, expression, base = failure
        charge, constant = Q(0), Q(base)
        for coefficient, window in expression.terms:
            a, d, slots = quantities(tape, [window], (lower, standby), unit)
            charge += coefficient * a
            constant -= coefficient * (d + standby * slots * unit)
        if charge * lower + constant != expression.value or charge < 0:
            raise ValueError("Expected an attainable monotone efficiency separator")
        if not charge:
            break
        lower = -constant / charge
    return {"minimum": None, "opening_power_slot_units": None, "evaluations": tested}


def retention_boundary(days, runs, capacity, limits, rounds, repeated):
    lower, upper = limits
    if condition(days, runs, capacity, upper, repeated)[0] is not None:
        return None
    if condition(days, runs, capacity, lower, repeated)[0] is None:
        return [lower, lower]
    if repeated:
        a = -min(row[1].value for row in days)
        b = -min(row[2].value for row in days)
        g = min(row[0].value for row in days)
        point = max(lower, a / (capacity - b), a / (a + g))
        return [point, point]
    for _ in range(rounds):
        middle = (lower + upper) / 2
        if condition(days, runs, capacity, middle, False)[0] is None:
            upper = middle
        else:
            lower = middle
    return [lower, upper]
