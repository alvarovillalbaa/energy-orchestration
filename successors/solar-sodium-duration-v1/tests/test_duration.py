from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from run_duration import label, windows


class DurationTests(unittest.TestCase):
    def test_strict_energy_and_inclusive_power(self):
        needed = (Q(1), Q(2))
        self.assertEqual(label(Q(2), Q(3), needed), "power_sufficient")
        self.assertEqual(label(Q(0), Q(1), needed), "unresolved")
        self.assertEqual(label(Q(0), Q(1, 2), needed), "energy_dominant")

    def test_correlated_cutoff_extrema_and_independent_check(self):
        plan = {"cutoffs_mV": [2000, 2010, 5], "reference_cutoffs_mV": [2005]}
        trace = {"cell": 1, "rate_label_C": 1, "source": "fixture",
                 "windows": [[2000, 8, 2, [7, 9], [1, 3]],
                             [2005, 5, 2, [4, 6], [1, 3]],
                             [2010, 1, 4, ["1/2", "3/2"], [2, 5]]]}
        pv = {"capacity_Wh": [Q(1), Q(2)], "converter_W": Q(1)}
        result = windows(plan, trace, pv, False)
        self.assertEqual(result, windows(plan, trace, pv, True))
        self.assertEqual(result["borders"]["cutoff_sensitivity"]["power_through_mV"], 2000)
        self.assertEqual(result["borders"]["cutoff_sensitivity"]["energy_from_mV"], 2010)
        self.assertEqual(result["reference"]["2005"]["duration_minutes"], [80, 360])
