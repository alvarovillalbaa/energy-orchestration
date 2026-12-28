from fractions import Fraction as Q
import unittest

from run_count import match


class CountTests(unittest.TestCase):
    def test_rounding_at_both_sides_of_the_work_bound(self):
        windows = [(2500, Q(4), Q(4), Q(4)), (3000, Q(6), Q(2), Q(21, 10)), (3500, Q(8), Q(1), Q(1))]
        self.assertEqual(match(Q(12), Q(4), windows)["minimum_strings"], [2, 2])
        report = match(Q(12), Q(41, 10), windows)
        self.assertEqual(report["minimum_strings"], [2, 3])
        self.assertEqual(report["minimum_possible_cutoffs_mV"], [3000])
        self.assertEqual(report["minimum_guaranteed_cutoffs_mV"], [2500, 3000])
        self.assertEqual(report["best_uniform_resource_derating"], {"cutoff_mV": 3000, "fraction": Q(19, 60)})
