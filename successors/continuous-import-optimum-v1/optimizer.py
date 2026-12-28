"""Whole-graph Bellman optimization with continuous and matched lattice stocks."""

from fractions import Fraction as Q
import time

import value


class ConditionError(RuntimeError):
    def __init__(self, cause, partial):
        super().__init__(str(cause)); self.partial = partial


def solve(blocks, progress=None):
    count = len(blocks)
    if not 0 < count <= 48: raise ValueError('bounded nonempty horizon')
    terminal = [() for _ in range(7)]; terminal[0] = ((Q(1), Q(1), Q(0), Q(0)),)
    terminal_grid = [(None,) * 9 for _ in range(7)]; terminal_grid[0] = tuple(Q(0) if e == 1 else None for e in value.GRID)
    layers = [None] * count + [terminal]
    lattice = [None] * count + [terminal_grid]
    proof = [None] * count
    started = time.monotonic(); processed = []
    try:
        for hour in reversed(range(count)):
            per_state = [[] for _ in range(7)]
            per_grid = [[[] for _ in range(9)] for _ in range(7)]
            edges = []
            for item in blocks[hour]:
                if time.monotonic() - started > 120: raise TimeoutError('condition 120 s budget')
                edge, frames = item['edge'], item['frames']
                if len(frames) != 4: raise ValueError('four quarters required')
                future = layers[hour + 1][edge['target_state']]
                finite = lattice[hour + 1][edge['target_state']]
                functions, finite_functions = [], []
                for frame in reversed(frames):
                    future = value.step(future, frame)
                    finite = value.lattice_step(finite, frame)
                    functions.append(future); finite_functions.append(finite)
                functions.reverse(); finite_functions.reverse()
                edges.append({'edge_id': edge['edge_id'], 'continuous_quarters': functions,
                              'lattice_quarters': finite_functions})
                per_state[edge['source_state']].extend(future)
                for i, cost in enumerate(finite):
                    if cost is not None: per_grid[edge['source_state']][i].append(cost)
            layers[hour] = [value.envelope(candidates) for candidates in per_state]
            lattice[hour] = [tuple(min(values) if values else None for values in state) for state in per_grid]
            proof[hour] = edges; processed.append(hour)
            if progress and hour % 6 == 0:
                progress({'hour': hour, 'continuous_pieces': sum(map(len, layers[hour])), 'elapsed_s': round(time.monotonic() - started, 2)})
            if time.monotonic() - started > 120: raise TimeoutError('condition 120 s budget')
    except Exception as cause:
        raise ConditionError(cause, {'layers': layers, 'lattice': lattice, 'proof': proof, 'processed_hours': processed}) from cause
    return {'layers': layers, 'lattice': lattice, 'proof': proof, 'processed_hours': processed,
            'continuous_optimum_kwh': value.at(layers[0][0], Q(1)), 'lattice_optimum_kwh': lattice[0][0][4]}


def reconstruct(result, blocks, action_builder, lattice=False):
    optimum = result['lattice_optimum_kwh' if lattice else 'continuous_optimum_kwh']
    if optimum is None: return None
    energy, thermal = Q(1), 0
    witness = {'thermal_states': [0], 'edge_ids': [], 'battery_energy_kwh': [energy], 'quarters': []}
    total = Q(0)
    for hour, block in enumerate(blocks):
        proofs = {p['edge_id']: p for p in result['proof'][hour]}
        suffix = result['lattice' if lattice else 'layers'][hour][thermal]
        current = suffix[value.GRID.index(energy)] if lattice else value.at(suffix, energy)
        selected = None
        for item in sorted(block, key=lambda item: (item['edge']['target_state'], item['edge']['edge_id'])):
            edge = item['edge']
            if edge['source_state'] != thermal: continue
            part = proofs[edge['edge_id']]['lattice_quarters' if lattice else 'continuous_quarters'][0]
            cost = part[value.GRID.index(energy)] if lattice else value.at(part, energy)
            if cost is not None and cost == current:
                selected = item; break
        if selected is None: raise AssertionError('no attaining thermal branch')
        edge = selected['edge']; future_state = edge['target_state']
        proof = proofs[edge['edge_id']]
        witness['edge_ids'].append(edge['edge_id']); witness['thermal_states'].append(future_state)
        for quarter, frame in enumerate(selected['frames']):
            if quarter < 3:
                future = proof['lattice_quarters' if lattice else 'continuous_quarters'][quarter + 1]
            else:
                future = result['lattice' if lattice else 'layers'][hour + 1][future_state]
            if lattice:
                row = value.lattice_costs(frame)[value.GRID.index(energy)]
                options = [(cost + tail, y) for cost, tail, y in zip(row, future, value.GRID)
                           if cost is not None and tail is not None]
                if not options: raise AssertionError('lost lattice continuation')
                _, after = min(options)
            else:
                _, after = value.best_next(future, frame, energy)
            action = action_builder(selected['full_frames'][quarter], energy, after)
            total += action['imported_kw'] * value.DT
            witness['quarters'].append({'slot': 4 * hour + quarter, 'thermal_edge_id': edge['edge_id'],
                                        'frame': selected['full_frames'][quarter], 'action': action})
            energy = after; witness['battery_energy_kwh'].append(energy)
        thermal = future_state
    if energy != 1 or thermal != 0 or total != optimum: raise AssertionError('terminal stock or optimum witness differs')
    witness['imported_energy_kwh'] = total
    return witness
