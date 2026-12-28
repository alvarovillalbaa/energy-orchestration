from fractions import Fraction as Q
import unittest

from run_full import solve, zero_openings
from audit_full import empty_handoff
from audit_retention import day_maps
from retention import daily


class FullRetentionTests(unittest.TestCase):
    def test_zero_retention_allows_first_day_stock_only(self):
        tape = [[(0, 2, 1)], [(3, 0, 1)]]
        spans = [(0, 1), (1, 2)]
        scans = daily(tape, spans, Q(1), Q(0), 1)
        self.assertEqual(zero_openings(scans, [(0, 2)], 6, False), [2])
        self.assertIsNone(zero_openings(scans, [(0, 2)], 6, True))
        self.assertEqual(empty_handoff(day_maps(tape, spans, Q(1), Q(0), 1, 6), [(0, 2)], False), [(2, 0)])

    def test_sub_half_observed_boundary(self):
        tape = [[(7, 0, 1)], [(0, 2, 1)]]
        spans = [(0, 1), (1, 2)]
        scans = daily(tape, spans, Q(1), Q(0), 1)
        answer = solve(scans, [(0, 2)], 8, ["1/2", "1/2"], 12, False)
        self.assertEqual(answer["bracket"], [Q(1, 4) - Q(1, 8192), Q(1, 4)])
        self.assertEqual(answer["opening_units"], [1])

    def test_arbitrary_replenishment_is_an_exact_endpoint(self):
        tape = [[(8, 0, 1), (0, 2, 1)]]
        spans = [(0, 1)]
        scans = daily(tape, spans, Q(1), Q(0), 1)
        answer = solve(scans, spans, 12, ["1/2", "1/2"], 5, True)
        self.assertEqual(answer["bracket"], [Q(1, 4), Q(1, 4)])
        self.assertEqual(answer["limiting_condition"], ["replenishment"])
