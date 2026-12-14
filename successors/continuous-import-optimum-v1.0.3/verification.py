"""Identical complete condition proof, with an explicit 240-second CPU allowance."""

from fractions import Fraction as Q
import time
import certify

inherited = certify.inherited
quarter = certify.quarter
verify_envelope = certify.verify_envelope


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
            if time.monotonic() - began > 240: raise TimeoutError('independent condition 240 s budget')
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
