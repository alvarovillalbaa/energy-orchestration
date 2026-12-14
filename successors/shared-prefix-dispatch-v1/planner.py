"""Exact Bellman prefix with an arbitrary accepted continuation value."""
from fractions import Fraction as Q
import time
import common

value = common.bindings.module('value')

def mean_card(cold, warm):
    a, ga = cold; b, gb = warm
    continuous = []
    for left, right in zip(a, b, strict=True):
        candidates = []
        for lo, hi, m, c in left:
            for low, high, n, d in right:
                x, y = max(lo, low), min(hi, high)
                if x <= y: candidates.append((x, y, (Q(m)+Q(n))/2, (Q(c)+Q(d))/2))
        continuous.append(value.envelope(candidates))
    finite = [tuple(None if x is None or y is None else (Q(x)+Q(y))/2
                    for x, y in zip(left, right, strict=True)) for left, right in zip(ga, gb, strict=True)]
    return continuous, finite

def solve(blocks, terminal):
    if len(blocks) != 24: raise ValueError('registered 24-hour prefix required')
    layers, lattice, proof = [None]*24+[terminal[0]], [None]*24+[terminal[1]], [None]*24
    began = time.monotonic()
    for hour in reversed(range(24)):
        by_state = [[] for _ in range(7)]; by_grid = [[[] for _ in range(9)] for _ in range(7)]; edges = []
        for item in blocks[hour]:
            if time.monotonic()-began > 120: raise TimeoutError('prefix condition 120 s budget')
            edge = item['edge']; future = layers[hour+1][edge['target_state']]; finite = lattice[hour+1][edge['target_state']]
            fs, gs = [], []
            for frame in reversed(item['frames']):
                future = value.step(future, frame); finite = value.lattice_step(finite, frame)
                fs.append(future); gs.append(finite)
            edges.append({'edge_id': edge['edge_id'], 'continuous_quarters': fs[::-1], 'lattice_quarters': gs[::-1]})
            by_state[edge['source_state']].extend(future)
            for i, cost in enumerate(finite):
                if cost is not None: by_grid[edge['source_state']][i].append(cost)
        layers[hour] = [value.envelope(c) for c in by_state]
        lattice[hour] = [tuple(min(c) if c else None for c in row) for row in by_grid]
        proof[hour] = edges
    return {'layers': layers, 'lattice': lattice, 'proof': proof, 'processed_hours': list(reversed(range(24))),
            'continuous_optimum_kwh': value.at(layers[0][0], Q(1)), 'lattice_optimum_kwh': lattice[0][0][4]}

def walk(result, blocks, arm, start=0, end=24, energy=Q(1), thermal=0):
    initial = common.scalar(result, arm, start, thermal, energy)
    if initial is None: return None
    finite = arm == 'quarter_kwh_lattice'
    key, part = ('lattice', 'lattice_quarters') if finite else ('layers', 'continuous_quarters')
    witness = {'thermal_states': [thermal], 'edge_ids': [], 'battery_energy_kwh': [energy], 'quarters': []}
    total = Q(0)
    for hour in range(start, end):
        proofs = {p['edge_id']: p for p in result['proof'][hour]}
        target = common.scalar(result, arm, hour, thermal, energy)
        selected = None
        for item in sorted(blocks[hour], key=lambda i: (i['edge']['target_state'], i['edge']['edge_id'])):
            edge = item['edge']
            if edge['source_state'] != thermal: continue
            f = proofs[edge['edge_id']][part][0]
            cost = f[value.GRID.index(energy)] if finite else value.at(f, energy)
            if cost is not None and cost == target: selected = item; break
        if selected is None: raise AssertionError('no attaining graph edge')
        edge = selected['edge']; next_state = edge['target_state']; p = proofs[edge['edge_id']]
        for q, frame in enumerate(selected['frames']):
            future = p[part][q+1] if q < 3 else result[key][hour+1][next_state]
            if finite:
                row = value.lattice_costs(frame)[value.GRID.index(energy)]
                options = [(Q(c)+Q(t), y) for c, t, y in zip(row, future, value.GRID, strict=True) if c is not None and t is not None]
                _, after = min(options)
            else: _, after = value.best_next(future, frame, energy)
            full = selected['full_frames'][q]
            action = common.inputs.inherited().selected_action(common.inputs.inherited().predecessor().Frame(**full), energy, after)
            action = {k: Q(v) for k, v in action.items()}
            total += action['imported_kw']/4
            witness['quarters'].append({'slot': hour*4+q, 'thermal_edge_id': edge['edge_id'], 'frame': full, 'action': action})
            energy = after; witness['battery_energy_kwh'].append(energy)
        thermal = next_state
        witness['thermal_states'].append(thermal); witness['edge_ids'].append(edge['edge_id'])
    continuation = common.scalar(result, arm, end, thermal, energy)
    if continuation is None or total+continuation != initial: raise AssertionError('path does not attain Bellman value')
    witness['imported_energy_kwh'] = total
    return witness

def join(prefix, suffix):
    if prefix['battery_energy_kwh'][-1] != suffix['battery_energy_kwh'][0] or prefix['thermal_states'][-1] != suffix['thermal_states'][0]:
        raise AssertionError('fork stock reset')
    return {k: prefix[k]+suffix[k][1:] for k in ('thermal_states', 'battery_energy_kwh')} | {
        k: prefix[k]+suffix[k] for k in ('edge_ids', 'quarters')} | {
        'imported_energy_kwh': prefix['imported_energy_kwh']+suffix['imported_energy_kwh']}

def trajectories(results, by, tails, compositions):
    rows = []
    for grid in (4, 2):
        for arm in common.ARMS:
            for policy in ('causal', 'oracle'):
                prefix = None
                for branch in common.BRANCHES:
                    result = results[grid, 'causal' if policy == 'causal' else branch]
                    optimum = common.scalar(result, arm)
                    if optimum is None:
                        rows.append({'grid_limit_kw': grid, 'arm': arm, 'policy': policy, 'branch': branch,
                                     'status': 'INFEASIBLE', 'witness': None, 'thermal_replay': None}); continue
                    if prefix is None or policy == 'oracle': prefix = walk(result, by['heating-mild', grid]['blocks'], arm)
                    tail = walk(tails[grid, branch], compositions[grid, branch]['blocks'], arm, 24, 48,
                                prefix['battery_energy_kwh'][-1], prefix['thermal_states'][-1])
                    witness = join(prefix, tail)
                    thermal = common.inputs.inherited().predecessor().replay_thermal_path(compositions[grid, branch]['case'], witness)
                    if not thermal['valid']: raise AssertionError('composed thermal replay failed')
                    rows.append({'grid_limit_kw': grid, 'arm': arm, 'policy': policy, 'branch': branch,
                                 'status': 'ATTAINED', 'witness': witness, 'thermal_replay': thermal})
    return rows
