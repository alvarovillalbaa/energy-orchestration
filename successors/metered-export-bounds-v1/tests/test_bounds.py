from fractions import Fraction as Q
import unittest

from bounds import energy_bounds, estimate_location


class ExportTests(unittest.TestCase):
    def test_exclusive_time_sharpens_upper_and_estimates_can_overstate(self):
        bounds = energy_bounds(Q(1), Q(3), Q(1), Q(6), Q(4), Q(2), True)
        self.assertEqual(bounds, (Q(1), Q(3, 2)))
        self.assertEqual(estimate_location(Q(2), bounds), ("above", Q(1, 2)))
        self.assertEqual(energy_bounds(Q(1), Q(3), Q(1), Q(6), Q(4), Q(2), False), (Q(1), Q(2)))

    def test_netting_can_remove_all_guaranteed_positive_export(self):
        bounds = energy_bounds(Q(3, 2), Q(1), Q(1), Q(6), Q(12), Q(21, 10), True)
        self.assertEqual(bounds, (Q(7, 20), Q(1)))
        self.assertEqual(estimate_location(Q(0), bounds), ("below", Q(7, 20)))
        self.assertEqual(estimate_location(Q(1), bounds), ("inside", Q(0)))

    def test_full_hour_at_rates_and_incompatible_cases(self):
        self.assertEqual(energy_bounds(Q(2), Q(3), Q(1), Q(6), Q(4), Q(2), True), (Q(1), Q(1)))
        self.assertEqual(energy_bounds(Q(4), Q(0), Q(1), Q(6), Q(4), Q(2), True), (Q(0), Q(0)))
        self.assertIsNone(energy_bounds(Q(4), Q(1), Q(1), Q(6), Q(4), Q(2), True))
        self.assertEqual(energy_bounds(Q(4), Q(1), Q(1), Q(6), Q(4), Q(2), False), (Q(1, 3), Q(1)))
        self.assertIsNone(energy_bounds(Q(5), Q(0), Q(1), Q(6), Q(4), Q(2), False))
        self.assertIsNone(energy_bounds(Q(0), Q(7), Q(1), Q(6), Q(4), Q(2), True))
