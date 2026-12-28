"""Exact fixtures for storage chronology and converter saturation."""

from fractions import Fraction as Q
from pathlib import Path
from random import Random
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from audit_native import backward_native
from grid_cap import Plant, change
from native import evaluate_native


PLANT = Plant(Q(1, 4), Q(2), Q(1), Q(1), Q(3), Q(3), Q(9, 10), Q(9, 10))


class NativeTests(unittest.TestCase):
    def test_same_total_with_different_opening_floor(self):
        a = evaluate_native([(0, 2_000_000)], [Q(1)], Q(0), PLANT)
        b = evaluate_native([(2_000_000, 0)], [Q(1)], Q(0), PLANT)
        self.assertEqual(a[1], b[1])
        self.assertEqual(a[2]["opening_floor_kWh"], Q(100, 32400))
        self.assertEqual(b[2]["opening_floor_kWh"], Q(19, 32400))

    def test_native_power_can_exceed_the_quarter_mean(self):
        peak, _, _ = evaluate_native([(0, 4_000_000)], [Q(4)], Q(0), PLANT)
        self.assertEqual(peak, 4)
        self.assertGreater(peak, PLANT.discharge)
        self.assertLessEqual(4 - 2, PLANT.discharge)

    def test_conversion_of_the_average_can_exceed_average_conversion(self):
        block = (0,) * 45 + (2_000_000,) * 45
        _, boundaries, ordered = evaluate_native([block], [Q(1)], Q(0), PLANT)
        self.assertEqual(boundaries["unbounded_increment_kWh"], Q(-19, 720))
        self.assertEqual(ordered["unbounded_increment_kWh"], boundaries["unbounded_increment_kWh"])
        self.assertEqual(change(Q(0), Q(0), PLANT), 0)

    def test_exact_rational_backward_proof_matches(self):
        random = Random(631)
        for _ in range(130):
            days = [tuple(random.randrange(7_000_000) for _ in range(20)) for _ in range(5)]
            loads = [Q(random.randrange(-2, 65), 11) for _ in range(5)]
            cap = Q(random.randrange(20), 3)
            self.assertEqual(evaluate_native(days, loads, cap, PLANT), backward_native(days, loads, cap, PLANT))
