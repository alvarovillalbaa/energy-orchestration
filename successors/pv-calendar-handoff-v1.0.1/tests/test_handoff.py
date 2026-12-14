from fractions import Fraction as Q
import unittest

from audit_calendar import certificate_rejection, verify_graph
from handoff import Day, evaluate_choices, inverse, invariant
from retention import Expression
from run_calendar import chronological


class HandoffTests(unittest.TestCase):
    def test_discounted_predecessor_cycle(self):
        values = evaluate_choices((1, 0), [Q(10)] * 2, [Q(-1), Q(4)], Q(1, 2))
        self.assertEqual(values, [Q(7, 3), Q(2, 3)])

    def test_single_day_replenishment_is_exact(self):
        days = [Day(Q(3), Q(1), Q(10))]
        row = inverse(days, [(0,)], 12)
        self.assertEqual(row["threshold"], [Q(3, 4), Q(3, 4)])
        self.assertEqual(row["exact_boundary"]["kind"], "self_replenishment")
        self.assertEqual(verify_graph(row, days, [{0}], Q(10), 12)[0], (Q(3, 4), Q(3, 4)))

    def test_repeat_of_low_gain_day_can_block_later_high_opening(self):
        days = [Day(Q(1, 2), Q(1), Q(10)), Day(Q(3), Q(5), Q(10))]
        graph = [(0, 1), (0, 1)]
        row = inverse(days, graph, 20)
        lo, hi = row["threshold"]
        self.assertLess(lo, Q(3, 4))
        self.assertGreaterEqual(hi, Q(3, 4))
        self.assertEqual(verify_graph(row, days, graph, Q(10), 20)[0], (lo, hi))
        values, trace = invariant(days, graph, [0, 0], Q(7, 10))
        self.assertIsNone(values)
        self.assertEqual(certificate_rejection(trace, days, graph, Q(7, 10)), "gain")

    def test_negative_self_repeat_fails_at_unit_retention(self):
        days = [Day(Q(0), Q(-1), Q(5))]
        row = inverse(days, [(0,)], 10)
        self.assertIsNone(row["threshold"])
        self.assertEqual(certificate_rejection(row["unit_retention_exclusion"], days, [(0,)], Q(1)),
                         "negative_self_repeat")

    def test_observed_reference_attains_its_direct_handoff(self):
        metrics = [tuple(Expression(Q(v)) for v in row) for row in [(-3, -3, -3, -3), (0, -4, 0, -4)]]
        days = [Day(Q(3), Q(-3), Q(7)), Day(Q(4), Q(0), Q(10))]
        check = chronological(metrics, days, [(0, 2)], Q(10), 1, 26)
        self.assertEqual(check["threshold"], [Q(4, 7), Q(4, 7)])
        self.assertEqual(check["opening_Wh_by_run"], [Q(10)])
