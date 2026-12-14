"""Separate source-trace reconstruction and exact action/information checks."""

from copy import deepcopy
from fractions import Fraction as Q
from itertools import combinations

from common import VERSION, digest, source_views


def audit(settings, report):
    assert report['status'] == 'PASS' and report['version'] == VERSION
    views = source_views(settings); rows = iter(report['rows']); blind_rows = iter(report['blind_cases'])
    quarter_count = thermal_count = thermal_fields = attained = negatives = blind_checked = 0
    bank_digests = {}
    for arm in settings['arms']:
        reconstructed_entries = []; initial_signatures = []
        for condition, source in views:
            witness = source['arms'][arm]['witness']; row = next(rows)
            assert (row['scenario_id'], row['grid_limit_kw'], row['arm']) == (source['scenario_id'], source['grid_limit_kw'], arm)
            energy = Q(1); thermal = 0; trace = []; total = Q(0); steps = []; edge = None
            for slot in range(192 if witness is not None else 1):
                base = condition['base_frames'][slot]; hour = condition['case']['hours'][slot // 4]
                obs = {'slot': slot, 'battery_energy_kwh': energy, 'thermal_state_at_hour_start': thermal,
                       'base_load_kw': Q(base['load']), 'pv_kw': Q(base['pv']), 'wind_kw': Q(base['wind']),
                       'grid_limit_kw': Q(base['grid']), 'outdoor_c': Q(hour['outdoor_c']), 'internal_kw': Q(hour['internal_kw'])}
                if slot == 0:
                    initial = deepcopy(obs); initial_signatures.append(tuple(obs[k] for k in settings['public_observation_fields']))
                if witness is None: break
                assert witness['battery_energy_kwh'][slot] == energy and witness['thermal_states'][slot // 4] == thermal
                thermal_command = None
                if slot % 4 == 0:
                    edge = next(e for e in hour['edges'] if e['edge_id'] == witness['edge_ids'][slot // 4])
                    assert edge['valid'] and edge['source_state'] == thermal
                    thermal_command = {'target_state': edge['target_state'], 'rates': {k: Q(edge['action'][k]) for k in settings['thermal_command_fields']}}
                    thermal_count += 1; thermal_fields += len(settings['thermal_command_fields'])
                quarter = witness['quarters'][slot]; action = quarter['action']
                assert quarter['slot'] == slot and quarter['thermal_edge_id'] == edge['edge_id']
                expected_frame = dict(base, load=base['load'] + edge['electrical_kw'])
                assert quarter['frame'] == expected_frame
                charge = Q(action['charge_kw']); discharge = Q(action['discharge_kw']); imp = Q(action['imported_kw']); exp = Q(action['exported_kw']); curt = Q(action['curtailed_kw'])
                assert all(v >= 0 for v in (charge, discharge, imp, exp, curt))
                assert charge * discharge == 0 and imp * exp == 0 and charge <= 3 and discharge <= 3
                assert imp <= Q(base['grid']) and exp <= Q(base['grid']) and curt <= Q(base['pv']) + Q(base['wind'])
                assert imp + discharge - charge - exp - curt == Q(expected_frame['load']) - Q(base['pv']) - Q(base['wind'])
                energy += (Q(0.9) * charge - discharge / Q(0.9)) / 4
                assert 0 <= energy <= 2 and energy == witness['battery_energy_kwh'][slot + 1]
                if arm == 'quarter_kwh_lattice': assert (energy * 4).denominator == 1
                command = {'thermal': thermal_command, 'battery': deepcopy(action)}
                steps.append({'observation': deepcopy(obs), 'command': deepcopy(command)})
                trace.append({'observation': obs, 'command': command})
                total += imp / 4; quarter_count += 1
                if slot % 4 == 3: thermal = edge['target_state']
            reconstructed_entries.append({'initial_observation': initial, 'feasible': witness is not None, 'steps': steps})
            if witness is None:
                assert row['status'] == 'SOURCE_INFEASIBLE' and row['quarters'] == 0; negatives += 1
            else:
                assert row['status'] == 'ATTAINED_FINITE_SUPPORT_OPTIMUM' and row['quarters'] == 192 and row['thermal_commands'] == 48
                assert energy == row['terminal_battery_energy_kwh'] == 1 and thermal == row['terminal_thermal_state'] == 0
                assert total == row['imported_energy_kwh'] == row['inherited_oracle_optimum_kwh'] == witness['imported_energy_kwh']
                assert row['trace_sha256'] == digest(trace) and row['identification_slot'] == 0
                assert row['online_scenario_identifiers'] is False and row['forecast_or_future_actual_fields_received'] is False
                attained += 1
        assert len(set(initial_signatures)) == 6
        bank_digests[arm] = digest(reconstructed_entries)
        for grid in (4., 2.):
            actual = next(blind_rows); group = [(c, v) for c, v in views if v['grid_limit_kw'] == grid]
            sets = []; infeasible = []; electrical = []
            for condition, source in group:
                b = condition['base_frames'][0]; electrical.append(tuple(Q(b[k]) for k in ('load', 'pv', 'wind', 'grid')))
                commands = sorted(set(Q(e['action']['heat_kw']) for e in condition['case']['hours'][0]['edges'] if e['source_state'] == 0 and e['valid']))
                sets.append({'scenario_id': source['scenario_id'], 'first_heat_kw': commands})
                if source['arms'][arm]['witness'] is None: infeasible.append(source['scenario_id'])
            assert len(group) == 3 and electrical.count(electrical[0]) == 3
            intersection = sorted(x for x in sets[0]['first_heat_kw'] if all(x in item['first_heat_kw'] for item in sets[1:]))
            separation = min(abs(a - b) for left, right in combinations(sets, 2) for a in left['first_heat_kw'] for b in right['first_heat_kw'])
            status = 'SOURCE_SUPPORT_HAS_INFEASIBLE_CASE' if infeasible else 'NO_COMMON_FIRST_GRAPH_HEAT_COMMAND' if not intersection else 'NOT_RULED_OUT_BY_FIRST_COMMAND'
            assert actual['arm'] == arm and actual['grid_limit_kw'] == grid and actual['status'] == status
            assert actual['first_heat_sets'] == sets and actual['common_first_heat_kw'] == intersection
            assert actual['minimum_pairwise_heat_gap_kw'] == separation and actual['individually_infeasible_cases'] == infeasible
            assert actual['support_cases'] == [v['scenario_id'] for c, v in group] and actual['initial_electric_observations_identical']
            blind_checked += 1
    assert next(rows, None) is next(blind_rows, None) is None
    assert report['compiled_bank_sha256'] == bank_digests
    assert report['counts']['attained_optima'] == attained == 9 and report['counts']['source_infeasible_rows'] == negatives == 3
    assert report['counts']['executed_quarters'] == quarter_count == 1728 and report['counts']['held_thermal_commands'] == thermal_count == 432
    return {'version': VERSION, 'status': 'PASS', 'runtime_rows_reconstructed': attained + negatives,
            'exact_quarter_balance_checks': quarter_count, 'admitted_thermal_commands_reconstructed': thermal_count,
            'thermal_command_fields_matched': thermal_fields, 'attaining_traces_reconstructed': attained,
            'individual_source_negatives_retained': negatives, 'blind_information_cases_reconstructed': blind_checked,
            'distinct_initial_support_signatures_per_arm': 6, 'imports_primary_controller_or_experiment': False,
            'global_certificate_and_full_thermal_equations_recomputed': False,
            'shared_dependencies': ['source admission and bounded witness decoding', 'accepted prior global/thermal certificates', 'written information and exact-coefficient definitions', 'canonical JSON hashing'],
            'new_measurements': 0, 'physical_validation': False, 'operating_authority': 'none'}
