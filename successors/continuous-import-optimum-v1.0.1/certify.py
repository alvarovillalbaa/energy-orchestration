"""The same independent polygon certificate, with clipped vertices and caching."""

from fractions import Fraction as Q
from functools import lru_cache
from bisect import bisect_left
from collections import defaultdict
import time
import bindings

inherited = bindings.module('checker')


def verify_envelope(claimed, candidates):
    if inherited.domains(claimed) != inherited.domains(candidates): raise AssertionError('Bellman domain incomplete')
    full = sorted(p for p in claimed if p[0] < p[1])
    if any(a[1] > b[0] for a, b in zip(full, full[1:])): raise AssertionError('overlapping interval interiors')
    ends = [p[1] for p in full]
    atoms = {}
    for lo, hi, m, b in claimed:
        if lo == hi: atoms[lo] = min(atoms.get(lo, m * lo + b), m * lo + b)
    point_cache = {}
    def point(x):
        if x in point_cache: return point_cache[x]
        i = bisect_left(ends, x)
        values = [m * x + b for lo, hi, m, b in full[i:i + 2] if lo <= x <= hi]
        if x in atoms: values.append(atoms[x])
        point_cache[x] = min(values) if values else None
        return point_cache[x]
    grouped = 1
    matching = defaultdict(list)
    for lo, hi, m, b in candidates:
        matching[m, b].append((lo, hi, Q(0), Q(0)))
        for x in {lo, hi}:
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
    covered = {key: inherited.domains(intervals) for key, intervals in matching.items()}
    for lo, hi, m, b in claimed:
        if lo == hi:
            if not any(a <= lo <= z and n * lo + c == m * lo + b for a, z, n, c in candidates):
                raise AssertionError('unattained Bellman point')
        elif not any(a <= lo and hi <= z for a, z in covered.get((m, b), ())):
            raise AssertionError('unattained Bellman interval')
        grouped += 1
    return grouped


def clip(polygon, function):
    if not polygon: return []
    result = []
    previous = polygon[-1]; old_value = function(previous)
    for current in polygon:
        new_value = function(current)
        if (old_value <= 0) != (new_value <= 0):
            ratio = old_value / (old_value - new_value)
            result.append(tuple(a + ratio * (b - a) for a, b in zip(previous, current)))
        if new_value <= 0: result.append(current)
        previous, old_value = current, new_value
    return result


def polygons(future, costs):
    answer = []
    for left, right, m, b in future:
        for lo, hi, a, c in costs:
            rectangle = [(Q(0), left), (Q(2), left), (Q(2), right), (Q(0), right)]
            polygon = clip(clip(rectangle, lambda p: lo - (p[1] - p[0])), lambda p: p[1] - p[0] - hi)
            points = {}
            for x, y in polygon:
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


@lru_cache(maxsize=512)
def quarter(claimed, future, frame):
    return verify_envelope(claimed, polygons(future, inherited.cost_pieces(frame)))


def verify_condition(result, blocks):
    quarter.cache_clear(); inherited.finite_matrix.cache_clear()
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
            if time.monotonic() - began > 120: raise TimeoutError('independent condition 120 s budget')
            edge, frames = item['edge'], item['frames']
            if len(record['continuous_quarters']) != 4 or len(record['lattice_quarters']) != 4:
                raise AssertionError('incomplete quarter certificate')
            for q in reversed(range(4)):
                future = layers[hour + 1][edge['target_state']] if q == 3 else record['continuous_quarters'][q + 1]
                finite = lattice[hour + 1][edge['target_state']] if q == 3 else record['lattice_quarters'][q + 1]
                grouped += quarter(record['continuous_quarters'][q], future, tuple(frames[q]))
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
    stats = quarter.cache_info()
    return {'verified_quarter_transforms': logical, 'grouped_exact_applications': grouped,
            'unique_polygon_queries': stats.misses, 'memoized_polygon_queries': stats.hits}
