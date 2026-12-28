"""Direct polygon audit and exact attaining-tree checks, without the planner."""
from fractions import Fraction as Q
from pathlib import Path
import sys
import time
import common

vertices = common.module('_shared_prefix_polygon_audit', common.HERE.parent / 'continuous-import-optimum-v1.0.4/verification.py')
inherited = vertices.inherited

def independent_process():
    forbidden = {common.HERE / 'planner.py', common.HERE.parent / 'continuous-import-optimum-v1/value.py',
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
    layers, lattice, proof = result['layers'], result['lattice'], result['proof']
    if len(layers) != 25 or len(lattice) != 25 or len(proof) != 24 or len(blocks) != 24: raise AssertionError('prefix dimensions')
    if layers[-1] != terminal[0] or lattice[-1] != terminal[1]: raise AssertionError('supplied terminal differs')
    if result['processed_hours'] != list(reversed(range(24))): raise AssertionError('incomplete processing')
    began = time.monotonic(); logical = grouped = 0
    for hour in reversed(range(24)):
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

def inspect_tree(rows, results, compositions, tails):
    witness_checker = common.module('_shared_prefix_witness_audit', common.OWNER / 'docs/results/2026/11-17/check_continuous_battery_feasibility_v1.py')
    tally = {'exact_bus_quarters_checked': 0, 'thermal_hours_checked': 0, 'thermal_scalar_comparisons': 0, 'maximum_thermal_discrepancy': 0.}
    expected_order = [(g,a,p,b) for g in (4,2) for a in common.ARMS for p in ('causal','oracle') for b in common.BRANCHES]
    if [(r['grid_limit_kw'],r['arm'],r['policy'],r['branch']) for r in rows] != expected_order: raise AssertionError('row identity/order')
    outcomes = []; prefix_pairs = 0
    for grid in (4,2):
        for arm in common.ARMS:
            costs = {}; fork = {}
            for policy in ('causal','oracle'):
                pair = [r for r in rows if (r['grid_limit_kw'],r['arm'],r['policy']) == (grid,arm,policy)]
                for row in pair:
                    branch = row['branch']; result = results[grid, 'causal' if policy == 'causal' else branch]
                    optimum = common.scalar(result, arm); w = row['witness']
                    if optimum is None:
                        if row['status'] != 'INFEASIBLE' or w is not None or row['thermal_replay'] is not None: raise AssertionError('negative not retained')
                        costs[policy, branch] = None; continue
                    if row['status'] != 'ATTAINED' or w is None: raise AssertionError('witness absent')
                    condition = compositions[grid, branch]
                    witness_checker.witness(common.adapt(w, row['thermal_replay']), condition['case'], condition['base_frames'], tally)
                    if arm == 'quarter_kwh_lattice' and any((Q(e)*4).denominator != 1 for e in w['battery_energy_kwh']): raise AssertionError('lattice violation')
                    prefix_cost = sum((Q(q['action']['imported_kw'])/4 for q in w['quarters'][:96]), Q(0))
                    tail_cost = sum((Q(q['action']['imported_kw'])/4 for q in w['quarters'][96:]), Q(0))
                    state, energy = w['thermal_states'][24], w['battery_energy_kwh'][96]
                    if prefix_cost+common.scalar(result, arm, 24, state, energy) != optimum: raise AssertionError('prefix attainment')
                    if tail_cost != common.scalar(tails[grid,branch], arm,24,state,energy): raise AssertionError('tail attainment')
                    if w['imported_energy_kwh'] != prefix_cost+tail_cost: raise AssertionError('energy total')
                    if policy == 'oracle' and w['imported_energy_kwh'] != optimum: raise AssertionError('oracle attainment')
                    costs[policy,branch] = w['imported_energy_kwh']; fork[policy,branch] = {'battery_kwh':energy,'thermal_kwh':state}
                if policy == 'causal' and pair[0]['witness'] is not None:
                    common.same_prefix(pair[0]['witness'], pair[1]['witness'])
                    if pair[0]['thermal_replay']['trace'][:24] != pair[1]['thermal_replay']['trace'][:24]: raise AssertionError('carried thermal prefix differs')
                    if common.observations(compositions[grid,common.BRANCHES[0]])[:24] != common.observations(compositions[grid,common.BRANCHES[1]])[:24]: raise AssertionError('information prefix differs')
                    prefix_pairs += 1
            means = {p: None if any(costs[p,b] is None for b in common.BRANCHES) else sum((Q(1,2)*costs[p,b] for b in common.BRANCHES),Q(0)) for p in ('causal','oracle')}
            causal = common.scalar(results[grid,'causal'],arm)
            if means['causal'] != causal: raise AssertionError('expected causal optimum not attained')
            gap = None if None in means.values() else means['causal']-means['oracle']
            if gap is not None and gap < 0: raise AssertionError('perfect information lower bound')
            outcomes.append({'grid_limit_kw':grid,'arm':arm,'causal_expected_import_kwh':means['causal'],
                             'oracle_expected_import_kwh':means['oracle'],'perfect_information_value_kwh':gap,
                             'branch_import_kwh':{p:{b:costs[p,b] for b in common.BRANCHES} for p in ('causal','oracle')},
                             'fork_stocks':{p:{b:fork.get((p,b)) for b in common.BRANCHES} for p in ('causal','oracle')},
                             'status':'PAIRED_OPTIMA' if gap is not None else 'INFEASIBLE_SUPPORT'})
    return outcomes, {**tally,'nonanticipating_prefix_pairs':prefix_pairs,
                      'attaining_trajectories':sum(r['witness'] is not None for r in rows),
                      'infeasible_trajectory_rows':sum(r['witness'] is None for r in rows)}
