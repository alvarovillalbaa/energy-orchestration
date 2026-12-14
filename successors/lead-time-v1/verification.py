"""Direct polygon audit and exact attaining-tree checks, without the planner."""
from fractions import Fraction as Q
from pathlib import Path
import sys
import time
import record
common = record.common

vertices = common.module('_shared_prefix_polygon_audit', common.HERE.parent / 'continuous-import-optimum-v1.0.4/verification.py')
inherited = vertices.inherited

def independent_process():
    forbidden = {common.HERE / 'planner.py', record.HERE / 'planner.py', common.HERE.parent / 'continuous-import-optimum-v1/value.py',
                 common.HERE.parent / 'continuous-import-optimum-v1/optimizer.py'}
    for module in list(sys.modules.values()):
        filename = getattr(module, '__file__', None)
        if filename and Path(filename).resolve() in forbidden: raise AssertionError('audit imported primary optimizer')

def verify_mean(claimed, cold, warm):
    functions, grids = claimed; a, ga = cold; b, gb = warm; checks = 0
    if len(functions) != 7 or len(grids) != 7: raise AssertionError('terminal state shape')
    for state in range(7):
        candidates = []
        # Enumerate the product of closed supports, including isolated atoms.
        for p in a[state]:
            for q in b[state]:
                lower, upper = max(p[0], q[0]), min(p[1], q[1])
                if lower <= upper:
                    candidates.append((lower, upper, (Q(p[2])+Q(q[2]))*Q(1,2), (Q(p[3])+Q(q[3]))*Q(1,2)))
        checks += vertices.verify_envelope(functions[state], candidates)
        expected = tuple(None if x is None or y is None else Q(1,2)*Q(x)+Q(1,2)*Q(y)
                         for x, y in zip(ga[state], gb[state], strict=True))
        if grids[state] != expected: raise AssertionError('mean lattice/domain differs')
    return checks

def verify_prefix(result, blocks, terminal):
    inherited.finite_matrix.cache_clear()
    n = len(blocks)
    layers, lattice, proof = result['layers'], result['lattice'], result['proof']
    if len(layers) != n+1 or len(lattice) != n+1 or len(proof) != n or not 0 <= n <= 24: raise AssertionError('prefix dimensions')
    if layers[-1] != terminal[0] or lattice[-1] != terminal[1]: raise AssertionError('supplied terminal differs')
    if result['processed_hours'] != list(reversed(range(n))): raise AssertionError('incomplete processing')
    began = time.monotonic(); logical = grouped = 0
    for hour in reversed(range(n)):
        if [e['edge_id'] for e in proof[hour]] != [e['edge']['edge_id'] for e in blocks[hour]]: raise AssertionError('graph branch identity')
        sources = [[] for _ in range(7)]; finite_sources = [[[] for _ in range(9)] for _ in range(7)]
        for item, record in zip(blocks[hour], proof[hour], strict=True):
            if time.monotonic()-began > 240: raise TimeoutError('audit condition 240 s budget')
            edge, frames = item['edge'], item['frames']
            if len(record['continuous_quarters']) != 4 or len(record['lattice_quarters']) != 4: raise AssertionError('quarter count')
            for q in reversed(range(4)):
                future = layers[hour+1][edge['target_state']] if q == 3 else record['continuous_quarters'][q+1]
                finite = lattice[hour+1][edge['target_state']] if q == 3 else record['lattice_quarters'][q+1]
                grouped += vertices.verify_envelope(record['continuous_quarters'][q], vertices.polygons(future, inherited.cost_pieces(tuple(frames[q]))))
                grouped += inherited.verify_lattice(record['lattice_quarters'][q], finite, tuple(frames[q])); logical += 1
            sources[edge['source_state']].extend(record['continuous_quarters'][0])
            for i, cost in enumerate(record['lattice_quarters'][0]):
                if cost is not None: finite_sources[edge['source_state']][i].append(cost)
        for state in range(7):
            grouped += vertices.verify_envelope(layers[hour][state], sources[state])
            if lattice[hour][state] != tuple(min(v) if v else None for v in finite_sources[state]): raise AssertionError('graph lattice minimum')
    if inherited.point_value(layers[0][0], Q(1)) != result['continuous_optimum_kwh'] or lattice[0][0][4] != result['lattice_optimum_kwh']:
        raise AssertionError('root optimum differs')
    return {'verified_quarter_transforms': logical, 'grouped_exact_applications': grouped}

