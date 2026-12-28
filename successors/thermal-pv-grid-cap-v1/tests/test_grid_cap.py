from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest


sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from audit_grid_cap import backward, check
from grid_cap import Plant, minimum_cap


class GridCapTests(unittest.TestCase):
    def verify(self, values, plant, expected, gate):
        tape = tuple(map(Q,values))
        card = minimum_cap(tape,plant)
        self.assertEqual(card["with_battery_kW"],expected)
        self.assertEqual(check(tape,plant,card),gate)
        self.assertTrue(backward(tape,expected,plant))
        if expected:
            self.assertFalse(backward(tape,expected-Q(1,10000),plant))
        return card

    def test_grid_cap_can_be_set_by_reserve(self):
        plant = Plant(Q(1),Q(2),Q(1),Q(1),Q(3),Q(3),Q(9,10),Q(9,10))
        self.verify([1],plant,Q(1),"terminal_stock")

    def test_saturation_between_subintervals_binds(self):
        plant = Plant(Q(1),Q(2),Q(1),Q(1),Q(3),Q(5),Q(1),Q(1))
        result = self.verify([0,0,6,6,0,0],plant,Q(5),"internal_stock")
        self.assertEqual(result["lower_certificate"]["interval"],[2,4])

    def test_power_limited_minimum(self):
        plant = Plant(Q(1,4),Q(2),Q(1),Q(1),Q(3),Q(3),Q(1),Q(1))
        self.verify([4,0,0,0],plant,Q(1),"discharge_power")

    def test_surplus_and_lossless_terminal_floor(self):
        plant = Plant(Q(1),Q(2),Q(1),Q(1),Q(3),Q(3),Q(1),Q(1))
        self.verify([-1,-2],plant,Q(0),"zero_import")
