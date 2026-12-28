from fractions import Fraction as Q
import unittest

from run_retention import daily, efficiency_boundary, retention_boundary
from audit_retention import day_maps, openings
from retention import condition


class RetentionTests(unittest.TestCase):
    def test_chronological_can_use_initial_stock_when_indefinite_fails(self):
        tape = [[(3, 0, 1)], [(0, 3, 1)], [(0, 6, 1)], [(6, 0, 1)]]
        spans = [(0, 2), (2, 4)]
        days = daily(tape, spans, Q(1), Q(0), 1)
        observed = [(0, 2)]
        self.assertIsNotNone(condition(days, observed, 10, Q(4, 5), False)[0])
        self.assertEqual(condition(days, observed, 10, Q(6, 7), False), (None, [7]))
        self.assertEqual(retention_boundary(days, observed, 10, (Q(1, 2), Q(1)), 8, True), [1, 1])

    def test_exact_efficiency_and_independent_strict_exclusion(self):
        tape = [[(8, 0, 1), (0, 3, 1)]]
        spans = [(0, 1)]
        reserve = efficiency_boundary(lambda e: daily(tape, spans, e, Q(0), 1),
                                      tape, spans, 10, Q(3, 4), Q(0), 1, (Q(1, 4), Q(1)), True)
        self.assertEqual(reserve["minimum"], Q(1, 2))
        self.assertEqual(reserve["opening_power_slot_units"], [3])
        self.assertIsNotNone(openings(day_maps(tape, spans, Q(1, 2), Q(0), 1, 10), spans, 10, Q(3, 4), True))
        self.assertIsNone(openings(day_maps(tape, spans, Q(1, 2), Q(0), 1, 10, below=True),
                                   spans, 10, Q(3, 4), True))

    def test_no_retention_can_repair_converter_independent_drawdown(self):
        tape = [[(0, 5, 1), (8, 0, 1)]]
        spans = [(0, 1)]
        days = daily(tape, spans, Q(1), Q(0), 1)
        self.assertIsNone(retention_boundary(days, spans, 4, (Q(1, 2), Q(1)), 8, False))
        self.assertIsNone(openings(day_maps(tape, spans, Q(1), Q(0), 1, 4), spans, 4, Q(1), True))
