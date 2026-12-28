"""Authored information, mutation, state and exact-balance controls."""

import ast
from copy import deepcopy
from fractions import Fraction as Q
from pathlib import Path
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import common
from controller import Controller, validate
from experiment import observation, validate_battery


def obs(slot=0, outdoor=2., energy=Q(1)):
    return {'slot': slot, 'battery_energy_kwh': energy, 'thermal_state_at_hour_start': 0,
            'base_load_kw': Q(1), 'pv_kw': Q(0), 'wind_kw': Q(0), 'grid_limit_kw': Q(4), 'outdoor_c': Q(outdoor), 'internal_kw': Q(1, 2)}


def entry(outdoor=2., feasible=True):
    return {'initial_observation': obs(outdoor=outdoor), 'feasible': feasible,
            'steps': [{'observation': obs(slot=j, outdoor=outdoor), 'command': {'thermal': None, 'battery': {'imported_kw': Q(1)}}} for j in range(2)] if feasible else []}


class InformationControls(unittest.TestCase):
    def test_current_observation_identifies_declared_support(self):
        a = entry(2.); b = entry(-8.); b['steps'][0]['command']['battery']['imported_kw'] = Q(2)
        controller = Controller([a, b]); self.assertEqual(controller.act(obs(outdoor=-8.))['battery']['imported_kw'], 2)

    def test_ambiguous_initial_support_refuses_compilation(self):
        with self.assertRaises(ValueError): Controller([entry(), entry()])

    def test_scenario_identifier_is_not_an_online_field(self):
        controller = Controller([entry()]); view = obs(); view['scenario_id'] = 'favorable'
        with self.assertRaises(ValueError): controller.act(view)
        self.assertEqual(controller.index, 0); self.assertIsNone(controller.selected)

    def test_forecast_or_future_array_is_not_an_online_field(self):
        for name in ('forecast', 'future_actuals', 'source_payload_hash'):
            controller = Controller([entry()]); view = obs(); view[name] = []
            with self.assertRaises(ValueError): controller.act(view)
            self.assertEqual(controller.index, 0)

    def test_missing_current_channel_refuses_before_selection(self):
        controller = Controller([entry()]); view = obs(); del view['outdoor_c']
        with self.assertRaises(ValueError): controller.act(view)
        self.assertIsNone(controller.selected)

    def test_nonfinite_and_boolean_observations_refused(self):
        for value in (True, float('nan'), float('inf'), '1'):
            view = obs(); view['pv_kw'] = value
            with self.assertRaises(ValueError): validate(view)

    def test_off_support_initial_observation_does_not_advance(self):
        controller = Controller([entry()])
        with self.assertRaises(ValueError): controller.act(obs(outdoor=9.))
        self.assertEqual(controller.index, 0); self.assertIsNone(controller.selected)

    def test_future_environment_change_cannot_change_current_action(self):
        controller_a = Controller([entry()]); controller_b = Controller([entry()])
        frame = {'load': 1., 'pv': 0., 'wind': 0., 'grid': 4.}
        actual_a = {'base_frames': [deepcopy(frame), deepcopy(frame)],
                    'case': {'hours': [{'outdoor_c': 2., 'internal_kw': .5}]}}
        actual_b = deepcopy(actual_a); actual_b['base_frames'][1]['load'] = 100.
        current_a = observation(actual_a, 0, Q(1), 0); current_b = observation(actual_b, 0, Q(1), 0)
        self.assertEqual(current_a, current_b)
        self.assertEqual(controller_a.act(current_a), controller_b.act(current_b))
        controller_a.act(observation(actual_a, 1, Q(1), 0))
        with self.assertRaises(ValueError): controller_b.act(observation(actual_b, 1, Q(1), 0))
        self.assertEqual(controller_b.index, 1)

    def test_later_off_support_branch_refuses_at_divergence(self):
        controller = Controller([entry()]); controller.act(obs())
        selected = controller.selected
        with self.assertRaises(ValueError): controller.act(obs(slot=1, outdoor=3.))
        self.assertEqual(controller.index, 1); self.assertEqual(controller.selected, selected)

    def test_carried_battery_state_is_verified(self):
        controller = Controller([entry()]); controller.act(obs())
        with self.assertRaises(ValueError): controller.act(obs(slot=1, energy=Q(3, 2)))
        self.assertEqual(controller.index, 1)

    def test_stale_observation_does_not_repeat_an_action(self):
        controller = Controller([entry()]); controller.act(obs())
        with self.assertRaises(ValueError): controller.act(obs())
        self.assertEqual(controller.index, 1)

    def test_infeasible_source_is_preserved_without_action(self):
        controller = Controller([entry(feasible=False)])
        with self.assertRaisesRegex(ValueError, 'individually infeasible'): controller.act(obs())
        self.assertEqual(controller.index, 0); self.assertIsNone(controller.selected)

    def test_constructor_and_returned_commands_do_not_alias_inputs(self):
        item = entry(); controller = Controller([item]); item['steps'][0]['command']['battery']['imported_kw'] = 9
        result = controller.act(obs()); self.assertEqual(result['battery']['imported_kw'], 1)
        result['battery']['imported_kw'] = 8
        self.assertEqual(next(iter(controller.entries.values()))['steps'][0]['command']['battery']['imported_kw'], 1)

    def test_exact_idle_battery_and_bus_balance(self):
        base = {'load': 1., 'pv': 0., 'wind': 0., 'grid': 4.}; edge = {'electrical_kw': 0.}
        action = {'charge_kw': Q(0), 'discharge_kw': Q(0), 'imported_kw': Q(1), 'exported_kw': Q(0), 'curtailed_kw': Q(0)}
        self.assertEqual(validate_battery(base, edge, Q(1), action, True), (Q(1), Q(1, 4)))

    def test_unclosed_site_or_simultaneous_battery_action_refused(self):
        base = {'load': 1., 'pv': 0., 'wind': 0., 'grid': 4.}; edge = {'electrical_kw': 0.}
        action = {'charge_kw': Q(1), 'discharge_kw': Q(1), 'imported_kw': Q(1), 'exported_kw': Q(0), 'curtailed_kw': Q(0)}
        with self.assertRaises(AssertionError): validate_battery(base, edge, Q(1), action, False)

    def test_exact_efficiency_and_continuous_inventory_are_distinct(self):
        base = {'load': 1., 'pv': 0., 'wind': 0., 'grid': 4.}; edge = {'electrical_kw': 0.}
        action = {'charge_kw': Q(1), 'discharge_kw': Q(0), 'imported_kw': Q(2), 'exported_kw': Q(0), 'curtailed_kw': Q(0)}
        energy, _ = validate_battery(base, edge, Q(1), action, False)
        self.assertEqual(energy, 1 + Q(.9) / 4)
        with self.assertRaises(AssertionError): validate_battery(base, edge, Q(1), action, True)

    def test_independent_checker_does_not_import_primary_runtime(self):
        tree = ast.parse((HERE / 'audit.py').read_text()); modules = [n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)]
        self.assertNotIn('controller', modules); self.assertNotIn('experiment', modules)

    def test_strict_json_and_source_escape_tampering_refused(self):
        with tempfile.TemporaryDirectory(prefix='en03-finite-support-unit-') as directory:
            root = Path(directory); path = root / 'tiny.json'; path.write_text('{"x":1,"x":2}')
            with self.assertRaises(ValueError): common.load(path)
            with self.assertRaises(ValueError): common.check_files(root, {'../escape': '0' * 64})


if __name__ == '__main__': unittest.main()
