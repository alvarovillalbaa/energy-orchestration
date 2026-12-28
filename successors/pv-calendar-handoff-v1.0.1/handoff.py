"""Exact upper stock maps for an admissible graph of replayed days."""

from fractions import Fraction as Q
from typing import NamedTuple


class Day(NamedTuple):
    opening: Q
    gain: Q
    closing: Q


def evaluate_choices(choices, bases, gains, retention):
    """Solve the current affine predecessor equations, including cycles."""
    values = [None] * len(choices)
    for target in range(len(choices)):
        path, visited = [], {}
        at = target
        while values[at] is None:
            previous = choices[at]
            if previous is None:
                values[at] = bases[at]
                break
            if at in visited:
                cycle = path[visited[at]:]
                if retention == 1:
                    raise ValueError("A lossless strict improvement cannot introduce a nonnegative-gain cycle")
                traversed = cycle[1:] + [at]
                total = sum(retention**n * gains[j] for n, j in enumerate(traversed, 1))
                values[at] = total / (1 - retention**len(cycle))
                break
            visited[at] = len(path)
            path.append(at)
            at = previous
        for day in reversed(path):
            if values[day] is None:
                previous = choices[day]
                values[day] = retention * (values[previous] + gains[previous])
    return values


def failure_trace(target, choices, anchors, values):
    trace = []
    seen = set()
    at = target
    while at not in seen:
        seen.add(at)
        source = choices[at]
        trace.append({"day": at, "parent": anchors[at] if source is None else source,
                      "bound": "closing_cap" if source is None else "gain",
                      "opening_upper_Wh": values[at]})
        if source is None:
            break
        at = source
    return {"kind": "affine_predecessors", "target": target, "trace": trace}


def invariant(days, incoming, anchors, retention):
    if retention == 1:
        loss_day = next((i for i, day in enumerate(days) if day.gain < 0), None)
        if loss_day is not None:
            return None, {"kind": "negative_self_repeat", "day": loss_day}
    bases = [retention * days[j].closing for j in anchors]
    gains = [d.gain for d in days]
    choices = (None,) * len(days)
    seen = set()
    while choices not in seen:
        seen.add(choices)
        values = evaluate_choices(choices, bases, gains, retention)
        first_bad = next((i for i, (value, day) in enumerate(zip(values, days, strict=True))
                          if value < day.opening), None)
        if first_bad is not None:
            return None, failure_trace(first_bad, choices, anchors, values)
        offers = [retention * (value + day.gain) for value, day in zip(values, days, strict=True)]
        candidate = list(choices)
        for target, allowed in enumerate(incoming):
            source = min(allowed, key=lambda i: (offers[i], i))
            lowest, choice = min((bases[target], None), (offers[source], source), key=lambda t: t[0])
            if lowest < values[target]:
                candidate[target] = choice
        if tuple(candidate) == choices:
            return values, None
        choices = tuple(candidate)
    raise ValueError("Strict stock-policy improvement repeated a policy")


def direct_bound(days, anchors):
    best = {"kind": "domain_floor", "ratio": Q(0)}
    for i, (day, source) in enumerate(zip(days, anchors, strict=True)):
        c = days[source].closing
        if c and day.opening / c > best["ratio"]:
            best = {"kind": "direct_handoff", "source": source, "target": i, "ratio": day.opening / c}
        if day.opening + day.gain > 0 and day.opening / (day.opening + day.gain) > best["ratio"]:
            best = {"kind": "self_replenishment", "day": i, "ratio": day.opening / (day.opening + day.gain)}
    return best


def inverse(days, incoming, rounds):
    anchors = [min(group, key=lambda j: (days[j].closing, j)) for group in incoming]
    high = Q(1)
    witness, rejection = invariant(days, incoming, anchors, high)
    if witness is None:
        return {"threshold": None, "unit_retention_exclusion": rejection}
    floor = direct_bound(days, anchors)
    low = floor["ratio"]
    at_floor, rejection = invariant(days, incoming, anchors, low)
    if at_floor is not None:
        return {"threshold": [low, low], "opening_invariant_Wh": at_floor, "exact_boundary": floor}
    for _ in range(rounds):
        probe = (low + high) / 2
        candidate, failure = invariant(days, incoming, anchors, probe)
        if candidate is None:
            low, rejection = probe, failure
        else:
            high, witness = probe, candidate
    return {"threshold": [low, high], "opening_invariant_Wh": witness,
            "excluded_lower_endpoint": rejection, "necessary_bound": floor}
