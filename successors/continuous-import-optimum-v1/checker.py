"""Independent polygon projection and whole-domain Bellman certificate checks.

No import of value.py or optimizer.py. Shared inputs provide only the pinned
domain gate, producer frames and original thermal replay helper.
"""

from fractions import Fraction as Q
from functools import lru_cache
from itertools import combinations
import time

ETA, DT = Q.from_float(.9), Q(1, 4)
GRID = tuple(Q(i, 4) for i in range(9))


def cost_at(frame, before, after):
    load, pv, wind, grid = map(Q, frame)
    delta = after - before
    charge, discharge = (delta / (DT * ETA), Q(0)) if delta >= 0 else (Q(0), -delta * ETA / DT)
    if max(charge, discharge) > 3: return None
    net = load + charge - pv - wind - discharge
    imported, exported = max(net, 0), min(max(-net, 0), grid)
    curtailed = max(-net - exported, 0)
    if imported > grid or curtailed > pv + wind: return None
    return imported * DT


def cost_pieces(frame):
    load, pv, wind, grid = map(Q, frame)
    demand = load - pv - wind
    b0, b1 = max(Q(-3), demand - grid), min(Q(3), load + grid)
    if b0 > b1: return ()
    increment = lambda b: -DT * b / ETA if b >= 0 else -DT * ETA * b
    first, last = increment(b1), increment(b0)
    knots = sorted({first, last, *[z for z in (Q(0), -DT * demand * ETA, -DT * demand / ETA) if first <= z <= last]})
    pairs = list(zip(knots, knots[1:])) or [(first, last)]
    pieces = []
    for lo, hi in pairs:
        def objective(z): return max(Q(0), DT * demand + (z * ETA if z <= 0 else z / ETA))
        if lo == hi: pieces.append((lo, hi, Q(0), objective(lo))); continue
        a = (objective(hi) - objective(lo)) / (hi - lo)
        b = objective(lo) - a * lo
        assert a * ((lo + hi) / 2) + b == objective((lo + hi) / 2)
        pieces.append((lo, hi, a, b))
    return tuple(pieces)


def polygon_candidates(future, costs):
    answer = []
    for left, right, m, b in future:
        for lo, hi, a, c in costs:
            lines = [(Q(1), Q(0), Q(0)), (Q(1), Q(0), Q(2)),
                     (Q(0), Q(1), left), (Q(0), Q(1), right),
                     (Q(-1), Q(1), lo), (Q(-1), Q(1), hi)]
            points = {}
            for (aa, bb, cc), (dd, ee, ff) in combinations(lines, 2):
                determinant = aa * ee - dd * bb
                if not determinant: continue
                x, y = (cc * ee - ff * bb) / determinant, (aa * ff - dd * cc) / determinant
                if 0 <= x <= 2 and left <= y <= right and lo <= y - x <= hi:
                    cost = a * (y - x) + c + m * y + b
                    points[x] = min(points.get(x, cost), cost)
            hull = []
            for point in sorted(points.items()):
                while len(hull) >= 2:
                    p, q = hull[-2:]
                    cross = (q[0] - p[0]) * (point[1] - q[1]) - (q[1] - p[1]) * (point[0] - q[0])
                    if cross > 0: break
                    hull.pop()
                hull.append(point)
            if len(hull) == 1:
                x, y = hull[0]; answer.append((x, x, Q(0), y))
            for p, q in zip(hull, hull[1:]):
                slope = (q[1] - p[1]) / (q[0] - p[0])
                answer.append((p[0], q[0], slope, p[1] - slope * p[0]))
    return answer


def domains(pieces):
    result = []
    for lo, hi, _, _ in sorted(pieces):
        if not 0 <= lo <= hi <= 2: raise AssertionError('invalid certified inventory domain')
        if result and lo <= result[-1][1]: result[-1] = (result[-1][0], max(result[-1][1], hi))
        else: result.append((lo, hi))
    return result


def point_value(pieces, x):
    return min((m * x + b for lo, hi, m, b in pieces if lo <= x <= hi), default=None)


def verify_envelope(claimed, candidates):
    if domains(claimed) != domains(candidates): raise AssertionError('Bellman domain incomplete')
    full = sorted(piece for piece in claimed if piece[0] < piece[1])
    if any(x[1] > y[0] for x, y in zip(full, full[1:])): raise AssertionError('noncanonical overlapping interval interiors')
    checks = 1
    # A lower bound on every candidate, including isolated candidate points.
    for lo, hi, m, b in candidates:
        for x in {lo, hi}:
            got = point_value(claimed, x)
            if got is None or got > m * x + b: raise AssertionError('Bellman lower bound violated')
            checks += 1
        for a, z, n, c in full:
            left, right = max(a, lo), min(z, hi)
            if left < right:
                if n * left + c > m * left + b or n * right + c > m * right + b:
                    raise AssertionError('open-interval Bellman lower bound violated')
                checks += 1
    # Every claimed line, or isolated point, is realized by an actual candidate.
    for lo, hi, m, b in claimed:
        matching = []
        for a, z, n, c in candidates:
            left, right = max(a, lo), min(z, hi)
            if left > right: continue
            if n == m:
                if b == c: matching.append((left, right, Q(0), Q(0)))
            else:
                cross = (b - c) / (n - m)
                if left <= cross <= right: matching.append((cross, cross, Q(0), Q(0)))
        if domains(matching) != [(lo, hi)]: raise AssertionError('unattained Bellman value')
        checks += 1
    return checks


@lru_cache(maxsize=256)
def finite_matrix(frame):
    return tuple(tuple(cost_at(frame, x, y) for y in GRID) for x in GRID)


def verify_lattice(claimed, future, frame):
    expected = []
    for costs in finite_matrix(frame):
        possible = [c + tail for c, tail in zip(costs, future) if c is not None and tail is not None]
        expected.append(min(possible) if possible else None)
    if tuple(expected) != tuple(claimed): raise AssertionError('lattice Bellman recurrence differs')
    return 9


def verify_condition(result, blocks):
    started = time.monotonic()
    layers, lattice, proof = result['layers'], result['lattice'], result['proof']
    count = len(blocks)
    terminal = [() for _ in range(7)]; terminal[0] = ((Q(1), Q(1), Q(0), Q(0)),)
    finite_terminal = [(None,) * 9 for _ in range(7)]
    finite_terminal[0] = tuple(Q(0) if e == 1 else None for e in GRID)
    assert layers[-1] == terminal and lattice[-1] == finite_terminal
    checks = quarter_checks = 0
    for hour in reversed(range(count)):
        if [p['edge_id'] for p in proof[hour]] != [e['edge']['edge_id'] for e in blocks[hour]]:
            raise AssertionError('missing or reordered graph branch')
        per_source = [[] for _ in range(7)]
        per_grid = [[[] for _ in range(9)] for _ in range(7)]
        for item, record in zip(blocks[hour], proof[hour], strict=True):
            if time.monotonic() - started > 120: raise TimeoutError('independent condition 120 s budget')
            edge, frames = item['edge'], item['frames']
            if len(record['continuous_quarters']) != 4 or len(record['lattice_quarters']) != 4:
                raise AssertionError('incomplete per-edge quarter certificate')
            for quarter in reversed(range(4)):
                future = layers[hour + 1][edge['target_state']] if quarter == 3 else record['continuous_quarters'][quarter + 1]
                finite = lattice[hour + 1][edge['target_state']] if quarter == 3 else record['lattice_quarters'][quarter + 1]
                candidates = polygon_candidates(future, cost_pieces(frames[quarter]))
                checks += verify_envelope(record['continuous_quarters'][quarter], candidates)
                checks += verify_lattice(record['lattice_quarters'][quarter], finite, frames[quarter])
                quarter_checks += 1
            per_source[edge['source_state']].extend(record['continuous_quarters'][0])
            for i, cost in enumerate(record['lattice_quarters'][0]):
                if cost is not None: per_grid[edge['source_state']][i].append(cost)
        for state in range(7):
            checks += verify_envelope(layers[hour][state], per_source[state])
            expected = tuple(min(values) if values else None for values in per_grid[state])
            if tuple(lattice[hour][state]) != expected: raise AssertionError('lattice graph-branch minimum differs')
            checks += 9
    assert point_value(layers[0][0], Q(1)) == result['continuous_optimum_kwh']
    assert lattice[0][0][4] == result['lattice_optimum_kwh']
    return {'verified_quarter_transforms': quarter_checks, 'grouped_exact_checks': checks}
