"""Independent polygon vertices without rational-key memoization overhead."""

from fractions import Fraction as Q
import time
from bisect import bisect_left
from collections import defaultdict
import certify

inherited = certify.inherited


def verify_envelope(claimed, candidates):
    if inherited.domains(claimed) != inherited.domains(candidates): raise AssertionError('Bellman domain incomplete')
    full = sorted(p for p in claimed if p[0] < p[1])
    if any(a[1] > b[0] for a, b in zip(full, full[1:])): raise AssertionError('overlapping interval interiors')
    ends = [p[1] for p in full]; atoms = {}
    def key(q): return q.numerator, q.denominator
    for lo, hi, m, b in claimed:
        if lo == hi: atoms[key(lo)] = min(atoms.get(key(lo), m * lo + b), m * lo + b)
    def point(x):
        i = bisect_left(ends, x)
        values = [m * x + b for lo, hi, m, b in full[i:i + 2] if lo <= x <= hi]
        if key(x) in atoms: values.append(atoms[key(x)])
        return min(values) if values else None
    grouped = 1; matching = defaultdict(list)
    for lo, hi, m, b in candidates:
        matching[key(m), key(b)].append((lo, hi, Q(0), Q(0)))
        for x in (lo, hi) if lo != hi else (lo,):
            actual = point(x)
            if actual is None or actual > m * x + b: raise AssertionError('Bellman point lower bound violated')
            grouped += 1
        i = bisect_left(ends, lo)
        while i < len(full) and full[i][0] < hi:
            a, z, n, c = full[i]; left, right = max(a, lo), min(z, hi)
            if left < right:
                slope, offset = n - m, c - b
                if (offset > 0 if slope == 0 else slope * left + offset > 0 or slope * right + offset > 0):
                    raise AssertionError('Bellman interval lower bound violated')
                grouped += 1
            i += 1
    covered = {k: inherited.domains(intervals) for k, intervals in matching.items()}
    for lo, hi, m, b in claimed:
        if lo == hi:
            if not any(a <= lo <= z and n * lo + c == m * lo + b for a, z, n, c in candidates):
                raise AssertionError('unattained Bellman point')
        elif not any(a <= lo and hi <= z for a, z in covered.get((key(m), key(b)), ())):
            raise AssertionError('unattained Bellman interval')
        grouped += 1
    return grouped


def polygons(future, costs):
    answer = []
    for left, right, m, b in future:
        for lo, hi, a, c in costs:
            # Every vertex lies on the rectangle boundary: the two strip
            # boundaries y-x=lo/hi are parallel and cannot meet each other.
            vertices = []
            for x in (Q(0), Q(2)):
                lower, upper = max(left, x + lo), min(right, x + hi)
                if lower <= upper: vertices.extend(((x, lower), (x, upper)))
            for y in (left, right):
                lower, upper = max(Q(0), y - hi), min(Q(2), y - lo)
                if lower <= upper: vertices.extend(((lower, y), (upper, y)))
            points = {}
            for x, y in vertices:
                cost = a * (y - x) + c + m * y + b; key = x.numerator, x.denominator
                if key not in points or cost < points[key][1]: points[key] = x, cost
            hull = []
            for point in sorted(points.values()):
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


def verify_condition(result, blocks):
    inherited.finite_matrix.cache_clear()
    layers, lattice, proof = result['layers'], result['lattice'], result['proof']
    terminal = [() for _ in range(7)]; terminal[0] = ((Q(1), Q(1), Q(0), Q(0)),)
    finite_terminal = [(None,) * 9 for _ in range(7)]
    finite_terminal[0] = tuple(Q(0) if x == 1 else None for x in inherited.GRID)
    if layers[-1] != terminal or lattice[-1] != finite_terminal: raise AssertionError('terminal certificate differs')
    began = time.monotonic(); logical = grouped = 0
    for hour in reversed(range(len(blocks))):
        if [e['edge_id'] for e in proof[hour]] != [e['edge']['edge_id'] for e in blocks[hour]]:
            raise AssertionError('complete graph branch identity differs')
        by_source = [[] for _ in range(7)]; finite_sources = [[[] for _ in range(9)] for _ in range(7)]
        for item, record in zip(blocks[hour], proof[hour], strict=True):
            if time.monotonic() - began > 240: raise TimeoutError('independent condition 240 s budget')
            edge, frames = item['edge'], item['frames']
            if len(record['continuous_quarters']) != 4 or len(record['lattice_quarters']) != 4:
                raise AssertionError('incomplete quarter certificate')
            for q in reversed(range(4)):
                future = layers[hour + 1][edge['target_state']] if q == 3 else record['continuous_quarters'][q + 1]
                finite = lattice[hour + 1][edge['target_state']] if q == 3 else record['lattice_quarters'][q + 1]
                grouped += verify_envelope(record['continuous_quarters'][q], polygons(future, inherited.cost_pieces(tuple(frames[q]))))
                grouped += inherited.verify_lattice(record['lattice_quarters'][q], finite, tuple(frames[q]))
                logical += 1
            by_source[edge['source_state']].extend(record['continuous_quarters'][0])
            for i, cost in enumerate(record['lattice_quarters'][0]):
                if cost is not None: finite_sources[edge['source_state']][i].append(cost)
        for state in range(7):
            grouped += verify_envelope(layers[hour][state], by_source[state])
            expected = tuple(min(v) if v else None for v in finite_sources[state])
            if lattice[hour][state] != expected: raise AssertionError('finite graph minimum differs')
    if inherited.point_value(layers[0][0], Q(1)) != result['continuous_optimum_kwh']:
        raise AssertionError('continuous optimum root differs')
    if lattice[0][0][4] != result['lattice_optimum_kwh']: raise AssertionError('finite optimum root differs')
    return {'verified_quarter_transforms': logical, 'grouped_exact_applications': grouped,
            'polygon_queries_computed': logical, 'memoized_polygon_queries': 0}
