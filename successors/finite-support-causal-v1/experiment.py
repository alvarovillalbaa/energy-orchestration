"""Compile the declared support offline and execute current-only observations."""

from copy import deepcopy
from fractions import Fraction as Q

from common import digest
from controller import Controller, FIELDS


def observation(condition, slot, energy, thermal):
    frame = condition['base_frames'][slot]; hour = condition['case']['hours'][slot // 4]
    return {'slot': slot, 'battery_energy_kwh': Q(energy), 'thermal_state_at_hour_start': thermal,
            'base_load_kw': Q(frame['load']), 'pv_kw': Q(frame['pv']), 'wind_kw': Q(frame['wind']),
            'grid_limit_kw': Q(frame['grid']), 'outdoor_c': Q(hour['outdoor_c']), 'internal_kw': Q(hour['internal_kw'])}


def rates(edge, fields): return {key: Q(edge['action'][key]) for key in fields}


def command_from_witness(condition, witness, slot, settings):
    thermal = None
    if slot % 4 == 0:
        hour = slot // 4; edge = next(item['edge'] for item in condition['blocks'][hour] if item['edge']['edge_id'] == witness['edge_ids'][hour])
        thermal = {'target_state': edge['target_state'], 'rates': rates(edge, settings['thermal_command_fields'])}
    return {'thermal': thermal, 'battery': deepcopy(witness['quarters'][slot]['action'])}


def compile_bank(views, arm, settings):
    entries = []
    for condition, view in views:
        witness = view['arms'][arm]['witness']; steps = []
        if witness is not None:
            for slot in range(settings['quarters']):
                obs = observation(condition, slot, witness['battery_energy_kwh'][slot], witness['thermal_states'][slot // 4])
                steps.append({'observation': obs, 'command': command_from_witness(condition, witness, slot, settings)})
        entries.append({'initial_observation': observation(condition, 0, Q(1), 0), 'feasible': witness is not None, 'steps': steps})
    return entries


def validate_battery(base, edge, before, action, lattice):
    eta = Q(0.9); dt = Q(1, 4)
    charge, discharge, imported, exported, curtailed = [Q(action[key]) for key in ('charge_kw', 'discharge_kw', 'imported_kw', 'exported_kw', 'curtailed_kw')]
    assert min(charge, discharge, imported, exported, curtailed) >= 0
    assert charge * discharge == imported * exported == 0 and max(charge, discharge) <= 3
    assert max(imported, exported) <= Q(base['grid']) and curtailed <= Q(base['pv']) + Q(base['wind'])
    load = Q(base['load'] + edge['electrical_kw'])
    assert Q(base['pv']) + Q(base['wind']) + imported + discharge == load + charge + exported + curtailed
    after = before + dt * (eta * charge - discharge / eta)
    assert 0 <= after <= 2 and (not lattice or (after * 4).denominator == 1)
    return after, imported * dt


def execute(condition, view, arm, bank, settings):
    row = {'scenario_id': view['scenario_id'], 'grid_limit_kw': view['grid_limit_kw'], 'arm': arm}
    controller = Controller(bank); source = view['arms'][arm]
    if source['witness'] is None:
        try: controller.act(observation(condition, 0, Q(1), 0))
        except ValueError as error:
            assert str(error) == 'source condition individually infeasible' and controller.index == 0 and controller.selected is None
            return {**row, 'status': 'SOURCE_INFEASIBLE', 'quarters': 0, 'reason': str(error)}
        raise AssertionError('infeasible source row produced a command')
    energy = Q(1); thermal = 0; edge = None; trace = []; total = Q(0); commands = 0
    for slot in range(settings['quarters']):
        obs = observation(condition, slot, energy, thermal); command = controller.act(obs)
        if slot % 4 == 0:
            body = command['thermal']; candidates = condition['case']['hours'][slot // 4]['edges']
            edge = next(e for e in candidates if e['valid'] and e['source_state'] == thermal and e['target_state'] == body['target_state'] and rates(e, settings['thermal_command_fields']) == body['rates'])
            commands += 1
        else: assert command['thermal'] is None
        energy, imported = validate_battery(condition['base_frames'][slot], edge, energy, command['battery'], arm == 'quarter_kwh_lattice')
        total += imported
        if slot % 4 == 3: thermal = edge['target_state']
        trace.append({'observation': obs, 'command': command})
    assert energy == 1 and thermal == 0 and total == source['witness']['imported_energy_kwh']
    return {**row, 'status': 'ATTAINED_FINITE_SUPPORT_OPTIMUM', 'quarters': len(trace), 'thermal_commands': commands,
            'imported_energy_kwh': total, 'inherited_oracle_optimum_kwh': source['witness']['imported_energy_kwh'],
            'terminal_battery_energy_kwh': energy, 'terminal_thermal_state': thermal, 'identification_slot': 0,
            'trace_sha256': digest(trace), 'online_scenario_identifiers': False, 'forecast_or_future_actual_fields_received': False}


def blind_certificate(views, arm, grid):
    group = [(condition, view) for condition, view in views if view['grid_limit_kw'] == grid]
    signatures = []; sets = []; individuals = []
    for condition, view in group:
        obs = observation(condition, 0, Q(1), 0)
        signatures.append(tuple(obs[key] for key in FIELDS if key not in ('outdoor_c', 'internal_kw')))
        values = sorted({Q(e['action']['heat_kw']) for e in condition['case']['hours'][0]['edges'] if e['valid'] and e['source_state'] == 0})
        sets.append({'scenario_id': view['scenario_id'], 'first_heat_kw': values})
        if view['arms'][arm]['witness'] is None: individuals.append(view['scenario_id'])
    assert len(group) == 3 and all(value == signatures[0] for value in signatures)
    common = set(sets[0]['first_heat_kw'])
    for item in sets[1:]: common.intersection_update(item['first_heat_kw'])
    gaps = [abs(a - b) for j, left in enumerate(sets) for right in sets[j + 1:] for a in left['first_heat_kw'] for b in right['first_heat_kw']]
    status = 'SOURCE_SUPPORT_HAS_INFEASIBLE_CASE' if individuals else 'NO_COMMON_FIRST_GRAPH_HEAT_COMMAND' if not common else 'NOT_RULED_OUT_BY_FIRST_COMMAND'
    return {'arm': arm, 'grid_limit_kw': grid, 'status': status, 'support_cases': [v['scenario_id'] for c, v in group],
            'initial_electric_observations_identical': True, 'first_heat_sets': sets, 'common_first_heat_kw': sorted(common),
            'minimum_pairwise_heat_gap_kw': min(gaps), 'individually_infeasible_cases': individuals,
            'scope': 'Necessary first-action condition of the same finite thermal graph;not a continuous-plant impossibility.'}
