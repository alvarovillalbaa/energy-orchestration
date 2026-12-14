"""Exact first shortfall on a graph with calendar-local incoming edges."""

from bisect import bisect_left, bisect_right
from collections import deque
from fractions import Fraction
from math import lcm


def supports(ordinals, radius):
    return [(bisect_left(ordinals, d - radius), bisect_right(ordinals, d + radius)) for d in ordinals]


def predecessors(offers, windows):
    """Least closing offer for each date window, with stable earliest ties."""
    queue = deque()
    added = 0
    for left, right in windows:
        while added < right:
            while queue and offers[queue[-1]] > offers[added]:
                queue.pop()
            queue.append(added)
            added += 1
        while queue[0] < left:
            queue.popleft()
        yield queue[0]


def shortest(maps, capacity, retention, windows, max_days):
    # At depth t, every numerator has denominator unit * retention.denominator**t.
    unit = lcm(capacity.denominator, *(v.denominator for row in maps for v in row))
    daily = [tuple(int(v * unit) for v in row) for row in maps]
    full = int(capacity * unit)
    openings = [full] * len(daily)
    ancestry = []
    scale = 1
    numerator, denominator = retention.as_integer_ratio()
    for day in range(1, max_days + 1):
        failure = next((i for i, (x, (a, _, _)) in enumerate(zip(openings, daily, strict=True))
                        if x < a * scale), None)
        if failure is not None:
            path = [failure]
            for layer in reversed(ancestry):
                path.append(layer[path[-1]])
            return {"status": "finite_failure", "first_failure_day": day, "profile_path": path[::-1],
                    "failure_opening_Wh": Fraction(openings[failure], unit * scale),
                    "required_opening_Wh": maps[failure][0]}
        if day < max_days:
            offers = [min(c * scale, x + g * scale) for x, (_, g, c) in zip(openings, daily, strict=True)]
            selected = list(predecessors(offers, windows))
            openings = [offers[i] * numerator for i in selected]
            scale *= denominator
            ancestry.append(selected)
    return {"status": "through_limit", "guaranteed_days": max_days}
