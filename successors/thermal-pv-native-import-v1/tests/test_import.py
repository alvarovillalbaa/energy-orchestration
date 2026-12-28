"""Exercise exact stock and power roots against the rational reference."""

from fractions import Fraction as Q
from pathlib import Path
from random import Random
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from audit_import import verify_path
from grid_cap import Plant, minimum_cap as reference_minimum
from import_cap import Tape, minimum_cap


def plant(opening=Q(1), capacity=Q(2)):
    return Plant(Q(1, 4), capacity, opening, opening, Q(3), Q(3), Q(9, 10), Q(9, 10))


def solve(net, equipment, original):
    quarters = [(0,)] * len(net)
    loads = list(map(Q, net))
    tape = Tape(quarters, loads, equipment)
    result = minimum_cap(tape, equipment.opening, equipment.capacity, Q(original))
    verify_path(quarters, loads, equipment, equipment.opening, equipment.capacity,
                result["minimum_cap_kW"], Q(original), result["lower_certificate"])
    return result


class ImportTests(unittest.TestCase):
    def test_terminal_stock_gives_fractional_cap(self):
        result = solve([1, 3], plant(), 0)
        self.assertEqual(result["minimum_cap_kW"], Q(381, 181))
        self.assertEqual(result["lower_certificate"]["bins"], [0, 2])
        self.assertEqual(result["lower_certificate"]["required_kWh"], 1)

    def test_power_bound_can_dominate(self):
        result = solve([5, 0, 0], plant(), 0)
        self.assertEqual(result["minimum_cap_kW"], 2)
        self.assertEqual(result["lower_certificate"], {"kind": "discharge_power", "bin": 0})

    def test_original_cap_already_serves_fixed_battery(self):
        result = solve([1, 3], plant(), 3)
        self.assertEqual(result["extra_cap_kW"], 0)
        self.assertEqual(result["lower_certificate"], {"kind": "original_cap"})

    def test_random_tapes_at_ten_second_scale_match_rational_solver(self):
        rng = Random(28)
        for _ in range(100):
            net = [Q(rng.randrange(-10, 30), 4) for _ in range(rng.randrange(2, 14))]
            equipment = plant(Q(rng.randrange(0, 8), 1500), Q(rng.randrange(9, 24), 1500))
            original = Q(rng.randrange(0, 8), 4)
            reference = reference_minimum(net, equipment._replace(hours=Q(1, 360)))
            self.assertEqual(solve(net, equipment, original)["minimum_cap_kW"],
                             max(original, reference["with_battery_kW"]))
