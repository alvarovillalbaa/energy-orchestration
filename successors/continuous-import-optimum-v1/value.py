"""Exact closed piecewise-affine Bellman functions, including endpoint atoms."""

from collections import defaultdict
from fractions import Fraction as Q
from functools import lru_cache
import heapq

CAPACITY = Q(2)
DT = Q(1, 4)
ETA = Q.from_float(.9)
POWER = Q(3)
MAX_PIECES = 512
MAX_CANDIDATES = 16384
GRID = tuple(Q(i, 4) for i in range(9))


def at(function, x):
    values = [m * x + b for lo, hi, m, b in function if lo <= x <= hi]
    return min(values) if values else None


def envelope(candidates):
    """Event sweep; only the lowest active intercept per slope can win."""
    if len(candidates) > MAX_CANDIDATES:
        raise RuntimeError('candidate piece budget exceeded')
    candidates = sorted(set(candidates))
    events = defaultdict(list)
    for index, segment in enumerate(candidates):
        lo, hi, m, b = segment
        if not (Q(0) <= lo <= hi <= CAPACITY): raise ValueError('piece outside inventory domain')
        events[lo].append((index, segment)); events[hi]
    positions = sorted(events)
    heaps, intervals, points = defaultdict(list), [], []
    for ei, x in enumerate(positions):
        for index, (_, hi, m, b) in events[x]: heapq.heappush(heaps[m], (b, index, hi))
        lines = []
        for m, heap in heaps.items():
            while heap and heap[0][2] < x: heapq.heappop(heap)
            if heap: lines.append((m, heap[0][0]))
        if lines: points.append((x, min(m * x + b for m, b in lines)))
        if ei + 1 == len(positions): continue
        right = positions[ei + 1]
        lines = []
        for m, heap in heaps.items():
            while heap and heap[0][2] <= x: heapq.heappop(heap)
            if heap: lines.append((m, heap[0][0]))
        if not lines: continue
        cuts = {x, right}
        for i, (m, b) in enumerate(lines):
            for n, c in lines[i + 1:]:
                if m != n:
                    cross = (c - b) / (m - n)
                    if x < cross < right: cuts.add(cross)
        cuts = sorted(cuts)
        for lo, hi in zip(cuts, cuts[1:]):
            mid = (lo + hi) / 2
            m, b = min(lines, key=lambda line: (line[0] * mid + line[1], line))
            if intervals and intervals[-1][1] == lo and intervals[-1][2:] == (m, b):
                old = intervals.pop(); intervals.append((old[0], hi, m, b))
            else: intervals.append((lo, hi, m, b))
    atoms, j = [], 0
    for x, cost in points:
        while j < len(intervals) and intervals[j][1] < x: j += 1
        values = [m * x + b for lo, hi, m, b in intervals[j:j + 2] if lo <= x <= hi]
        if values and cost > min(values): raise AssertionError('closed endpoint lost')
        if not values or cost < min(values): atoms.append((x, x, Q(0), cost))
    result = tuple(sorted(intervals + atoms))
    if len(result) > MAX_PIECES: raise RuntimeError('value-function piece budget exceeded')
    return result


@lru_cache(maxsize=1024)
def stage_parts(frame):
    """frame = native rounded load, PV, wind, grid; return w(delta)."""
    load, pv, wind, grid = map(Q, frame)
    if min(load, pv, wind, grid) < 0: raise ValueError('nonnegative site frame required')
    demand = load - pv - wind
    low, high = max(-POWER, demand - grid), min(POWER, load + grid)
    if low > high: return ()
    def delta(power): return -DT * power / ETA if power >= 0 else -DT * ETA * power
    lo, hi = delta(high), delta(low)
    def cost(z): return max(Q(0), DT * demand + (ETA * z if z <= 0 else z / ETA))
    if lo == hi: return ((lo, hi, Q(0), cost(lo)),)
    cuts = {lo, hi}
    for point in (Q(0), -DT * demand / ETA, -DT * demand * ETA):
        if lo < point < hi: cuts.add(point)
    result = []
    for left, right in zip(sorted(cuts), sorted(cuts)[1:]):
        middle = (left + right) / 2
        m = (ETA if middle <= 0 else 1 / ETA) if cost(middle) > 0 else Q(0)
        b = DT * demand if m else Q(0)
        # Some zero candidates belong to the other sign branch; splitting there
        # is harmless, while this direct midpoint identity protects the formula.
        assert m * middle + b == cost(middle)
        result.append((left, right, m, b))
    return tuple(result)


def candidates(future, costs):
    answer = []
    for left, right, m, b in future:
        for lo, hi, a, c in costs:
            domain_lo, domain_hi = max(Q(0), left - hi), min(CAPACITY, right - lo)
            if domain_lo > domain_hi: continue
            slope = a + m
            if slope >= 0:
                split = left - lo
                branches = [(domain_lo, min(domain_hi, split), -a, b + c + slope * left),
                            (max(domain_lo, split), domain_hi, m, b + c + slope * lo)]
            else:
                split = right - hi
                branches = [(domain_lo, min(domain_hi, split), m, b + c + slope * hi),
                            (max(domain_lo, split), domain_hi, -a, b + c + slope * right)]
            answer.extend(piece for piece in branches if piece[0] <= piece[1])
    return answer


def step(future, frame):
    return envelope(candidates(future, stage_parts(frame)))


def best_next(future, frame, before):
    possibilities = []
    for left, right, m, b in future:
        for lo, hi, a, c in stage_parts(frame):
            low, high = max(lo, left - before), min(hi, right - before)
            if low <= high:
                change = low if a + m >= 0 else high
                after = before + change
                possibilities.append((a * change + c + m * after + b, after))
    if not possibilities: raise ValueError('no attaining battery continuation')
    return min(possibilities)


@lru_cache(maxsize=256)
def lattice_costs(frame):
    costs = stage_parts(frame)
    return tuple(tuple(at(costs, y - x) for y in GRID) for x in GRID)


def lattice_step(future, frame):
    matrix = lattice_costs(frame)
    return tuple(min((c + v for c, v in zip(row, future) if c is not None and v is not None), default=None)
                 for row in matrix)
