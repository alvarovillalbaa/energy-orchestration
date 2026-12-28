import unittest
from fractions import Fraction as F

import reachability as m


def frame(load=1, generation=0, grid=2):
    # dataclass is required by retained witness serialization.
    from energy_orchestration.model import Frame
    return Frame(load, generation, 0, .12, .05, grid)


def edge(before=0, after=0, identity="fixture"):
    return {"source_state": before, "target_state": after, "edge_id": identity}


class ReachabilityTests(unittest.TestCase):
    def test_interval_union_retains_gaps_and_touching_endpoints(self):
        self.assertEqual(m.merge([(F(0), F(1, 4)), (F(1, 2), F(1)), (F(1), F(2))]),
                         ((F(0), F(1, 4)), (F(1, 2), F(2))))
        self.assertFalse(m.contains(m.merge([(F(0), F(1, 4)), (F(1, 2), F(1))]), F(1, 3)))

    def test_outage_empty_generation_cannot_dump_battery_into_curtailment(self):
        low, high = m.delta_bounds(frame(0, 0, 0))
        self.assertEqual((low, high), (F(0), F(0)))
        with self.assertRaisesRegex(ValueError, "curtailment"):
            m.selected_action(frame(0, 0, 0), F(1), F(3, 4))

    def test_required_discharge_and_charge_headroom(self):
        lo, hi = m.delta_bounds(frame(3, 0, 2))
        self.assertEqual(hi, -m.DT / m.EFF)
        self.assertEqual(lo, -3 * m.DT / m.EFF)
        self.assertIsNone(m.delta_bounds(frame(6, 0, 2)))
        lo, hi = m.delta_bounds(frame(1, 0, 2))
        self.assertEqual(hi, m.DT * m.EFF)

    def test_preimage_preserves_capacity_and_singleton(self):
        self.assertEqual(m.preimage(((F(1), F(1)),), (F(-1, 2), F(1, 4))), ((F(3, 4), F(3, 2)),))
        self.assertEqual(m.preimage(((F(0), F(0)),), (F(1), F(2))), ())
        self.assertEqual(m.preimage(((F(0), F(2)),), None), ())

    def test_every_rational_action_in_delta_interval_has_exact_balances(self):
        for load, generation, grid in [(0, 0, 0), (3, 0, 2), (0, 4, 0), (1, 2, 2)]:
            f = frame(load, generation, grid)
            lo, hi = m.delta_bounds(f)
            for i in range(17):
                delta = lo + (hi - lo) * F(i, 16)
                before = max(F(0), -delta)
                if before + delta <= 2:
                    a = m.selected_action(f, before, before + delta)
                    self.assertEqual(m.DT * (m.EFF * a['charge_kw'] - a['discharge_kw'] / m.EFF), delta)

    def test_coarse_lattice_failure_has_continuous_constructive_witness(self):
        frames = (frame(0, .5, 0), frame(.3, 0, 0), frame(0, 0, 0), frame(0, 0, 0))
        result = m.solve([[(edge(), frames)]])
        self.assertEqual(result['status'], 'continuous_battery_feasible')
        states = result['witness']['battery_energy_kwh']
        self.assertEqual((states[0], states[-1]), (F(1), F(1)))
        self.assertTrue(any((e * 4).denominator != 1 for e in states))
        # Independent enumeration of the original nine-state lattice.
        reachable = {F(1)}
        for f in frames:
            nxt = set()
            for a in reachable:
                for b in [F(i, 4) for i in range(9)]:
                    try:
                        m.selected_action(f, a, b)
                    except ValueError:
                        continue
                    nxt.add(b)
            reachable = nxt
        self.assertNotIn(F(1), reachable)

    def test_thermal_path_must_reach_terminal_zero(self):
        block = [(edge(0, 1), (frame(),) * 4)]
        self.assertEqual(m.solve([block])['status'], 'continuous_battery_infeasible')

    def test_missing_quarters_are_an_error_instead_of_a_free_transition(self):
        r = m.solve([[(edge(), ())]])
        self.assertEqual(r['status'], 'reachability_error')
        self.assertIn('four', r['failure']['reason'])

    def test_strict_terminal_energy_cannot_be_created(self):
        frames = (frame(3, 0, 2),) * 4
        self.assertEqual(m.solve([[(edge(), frames)]])['status'], 'continuous_battery_infeasible')

    def test_full_horizon_carries_energy_across_midnight(self):
        # Empty outage slots hold inventory exactly; no day boundary reinitialization.
        blocks = [[(edge(identity=str(i)), (frame(0, 0, 0),) * 4)] for i in range(25)]
        r = m.solve(blocks)
        self.assertEqual(r['status'], 'continuous_battery_feasible')
        self.assertEqual(len(r['witness']['quarters']), 100)
        self.assertEqual(r['witness']['battery_energy_kwh'][96:98], [F(1), F(1)])

    def test_reconstruction_failure_retains_partial_ledger(self):
        from unittest.mock import patch
        original = m.selected_action
        count = 0
        def fail_third(*args):
            nonlocal count
            count += 1
            if count == 3:
                raise ArithmeticError('manufactured')
            return original(*args)
        with patch.object(m, 'selected_action', fail_third):
            r = m.solve([[(edge(), (frame(),) * 4)]])
        self.assertEqual(r['status'], 'witness_error')
        self.assertEqual(len(r['witness']['quarters']), 2)

    def test_budget_error_is_retained_instead_of_infeasibility(self):
        from unittest.mock import patch
        with patch.object(m, 'MAX_COMPONENTS', 0):
            r = m.solve([[(edge(), (frame(),) * 4)]])
        self.assertEqual(r['status'], 'reachability_error')
        self.assertIn('budget', r['failure']['reason'])


if __name__ == '__main__':
    unittest.main()
