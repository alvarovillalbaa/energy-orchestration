from fractions import Fraction as Q
from pathlib import Path
import random
import sys
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import checker
import optimizer
import value
import inputs


def edge(name, source, target, frames):
    return {'edge': {'edge_id': name, 'source_state': source, 'target_state': target},
            'frames': tuple(frames),
            'full_frames': [dict(zip(('load', 'pv', 'wind', 'grid'), frame)) for frame in frames]}


def action(frame, before, after):
    packed = tuple(frame[k] for k in ('load', 'pv', 'wind', 'grid'))
    cost = checker.cost_at(packed, before, after)
    if cost is None: raise AssertionError('unphysical manufactured action')
    return {'imported_kw': cost / value.DT}


class EnvelopeControls(unittest.TestCase):
    def test_nonconvex_minimum_not_convex_hull(self):
        f = value.envelope([(Q(0), Q(2), Q(1), Q(0)), (Q(0), Q(2), Q(-1), Q(2))])
        self.assertEqual(value.at(f, Q(1)), 1)
        self.assertEqual(value.at(f, Q(0)), 0)
        checker.verify_envelope(f, [(Q(0), Q(2), Q(1), Q(0)), (Q(0), Q(2), Q(-1), Q(2))])

    def test_interior_point_atom_is_not_smeared(self):
        raw = [(Q(0), Q(2), Q(0), Q(1)), (Q(1), Q(1), Q(0), Q(0))]
        f = value.envelope(raw)
        self.assertEqual(value.at(f, Q(1)), 0)
        self.assertEqual(value.at(f, Q(999, 1000)), 1)
        checker.verify_envelope(f, raw)

    def test_closed_boundary_jump(self):
        raw = [(Q(0), Q(1), Q(0), Q(1)), (Q(1), Q(2), Q(0), Q(2)), (Q(1), Q(1), Q(0), Q(0))]
        f = value.envelope(raw)
        self.assertEqual(value.at(f, Q(1)), 0)
        self.assertEqual(value.at(f, Q(1001, 1000)), 2)
        checker.verify_envelope(f, raw)

    def test_disconnected_domains_remain_disconnected(self):
        f = value.envelope([(Q(0), Q(1, 2), Q(0), Q(0)), (Q(3, 2), Q(2), Q(0), Q(0))])
        self.assertIsNone(value.at(f, Q(1)))

    def test_no_renewable_curtailment_of_battery_energy(self):
        self.assertEqual(value.stage_parts((0, 0, 0, 0)), ((Q(0), Q(0), Q(0), Q(0)),))

    def test_stage_charge_and_discharge_slopes(self):
        f = value.stage_parts((2, 0, 0, 4))
        self.assertEqual(value.at(f, Q(1, 10)), Q(1, 2) + Q(1, 10) / value.ETA)
        self.assertEqual(value.at(f, Q(-1, 10)), Q(1, 2) - Q(1, 10) * value.ETA)

    def test_terminal_singleton_transforms_exactly(self):
        future = ((Q(1), Q(1), Q(0), Q(0)),)
        frame = (2, 0, 0, 4)
        f = value.step(future, frame)
        checker.verify_envelope(f, checker.polygon_candidates(future, checker.cost_pieces(frame)))
        self.assertEqual(value.at(f, Q(1)), Q(1, 2))

    def test_zero_increment_preserves_point_atom(self):
        future = value.envelope([(Q(0), Q(2), Q(0), Q(1)), (Q(1), Q(1), Q(0), Q(0))])
        transformed = value.step(future, (0, 0, 0, 0))
        self.assertEqual(value.at(transformed, Q(1)), 0)
        self.assertEqual(value.at(transformed, Q(1, 2)), 1)

    def test_polygon_audit_refuses_forged_lower_cost(self):
        with self.assertRaises(AssertionError):
            checker.verify_envelope(((Q(0), Q(2), Q(0), Q(-1)),), [(Q(0), Q(2), Q(0), Q(0))])

    def test_polygon_audit_refuses_missing_domain_point(self):
        with self.assertRaises(AssertionError): checker.verify_envelope((), [(Q(1), Q(1), Q(0), Q(0))])

    def test_random_manufactured_piecewise_transforms(self):
        rng = random.Random(3716)
        for _ in range(30):
            raw = []
            for _ in range(4):
                lo, hi = sorted(Q(rng.randrange(9), 4) for _ in range(2))
                raw.append((lo, hi, Q(rng.randrange(-3, 3), 2), Q(rng.randrange(6))))
            future = value.envelope(raw)
            frame = tuple(Q(rng.randrange(5), 2) for _ in range(4))
            actual = value.step(future, frame)
            checker.verify_envelope(actual, checker.polygon_candidates(future, checker.cost_pieces(frame)))

    def test_piece_budget_is_error_not_empty_set(self):
        with patch.object(value, 'MAX_PIECES', 0):
            with self.assertRaises(RuntimeError): value.envelope([(Q(1), Q(1), Q(0), Q(0))])


class GraphControls(unittest.TestCase):
    def test_continuous_renewable_recovery_improves_imports(self):
        frames = [(0, Q(1, 10), 0, 4), (1, 0, 0, 4), (0, 0, 0, 4), (0, 0, 0, 4)]
        blocks = [[edge('a', 0, 0, frames)]]
        result = optimizer.solve(blocks)
        self.assertEqual(result['lattice_optimum_kwh'], Q(1, 4))
        self.assertEqual(result['continuous_optimum_kwh'], Q(1, 4) - value.ETA ** 2 / 40)
        checker.verify_condition(result, blocks)
        witness = optimizer.reconstruct(result, blocks, action)
        self.assertEqual(witness['battery_energy_kwh'][-1], 1)

    def test_continuous_feasible_lattice_infeasible(self):
        frames = [(Q(21, 10), 0, 0, 2)] + [(Q(2, 5), 0, 0, Q(1, 2))] * 3
        blocks = [[edge('a', 0, 0, frames)]]; result = optimizer.solve(blocks)
        self.assertIsNone(result['lattice_optimum_kwh'])
        self.assertEqual(result['continuous_optimum_kwh'], Q(33, 40) + (1 / value.ETA ** 2 - 1) / 40)
        checker.verify_condition(result, blocks)

    def test_complete_negative_condition(self):
        blocks = [[edge('a', 0, 0, [(4, 0, 0, 0)] * 4)]]; result = optimizer.solve(blocks)
        self.assertIsNone(result['continuous_optimum_kwh']); self.assertIsNone(result['lattice_optimum_kwh'])
        checker.verify_condition(result, blocks)

    def test_global_discrete_thermal_choice(self):
        frames = lambda load: [(load, 0, 0, 4)] * 4
        blocks = [[edge('a', 0, 0, frames(2)), edge('b', 0, 1, frames(3))],
                  [edge('c', 0, 0, frames(2)), edge('d', 1, 0, frames(0))]]
        result = optimizer.solve(blocks)
        self.assertEqual(result['continuous_optimum_kwh'], 3)
        witness = optimizer.reconstruct(result, blocks, action)
        self.assertEqual(witness['thermal_states'], [0, 1, 0])
        checker.verify_condition(result, blocks)

    def test_resource_error_retains_partial_state(self):
        blocks = [[edge('a', 0, 0, [(1, 0, 0, 4)] * 4)]]
        with patch.object(value, 'MAX_CANDIDATES', 0):
            with self.assertRaises(optimizer.ConditionError) as raised: optimizer.solve(blocks)
        self.assertIn('layers', raised.exception.partial)


class InputControls(unittest.TestCase):
    def test_explicit_logical_research_input_gate(self):
        conditions, binding = inputs.load('2026-01-01T00:00:00Z')
        self.assertEqual(len(conditions), 6)
        self.assertEqual(sum(len(c['base_frames']) for c in conditions), 1152)
        self.assertEqual(binding['admission_sha256'], inputs.ADMISSION_SHA)

    def test_outside_logical_gate_rejected(self):
        with self.assertRaises(ValueError): inputs.load('2026-01-01T00:02:00Z')


if __name__ == '__main__': unittest.main()
