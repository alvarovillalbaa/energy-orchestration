"""Check the exact no-solar threshold and a PV-dependent causal witness."""

from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from run_no_preview import Tape, causal, minimum_cap, oracle
from causal_reserve import after_quarter_reserves, increment
from grid_cap import Plant

PLANT = Plant(Q(1, 4), Q(2), Q(1), Q(1), Q(3), Q(3), Q(9, 10), Q(9, 10))


class CausalReserveTest(unittest.TestCase):
    def test_exact_terminal_cut(self):
        loads = (Q(4), Q(0))
        no_solar = minimum_cap(loads, PLANT)
        self.assertEqual(no_solar["with_battery_kW"], Q(400, 181))
        self.assertEqual(no_solar["lower_certificate"]["kind"], "terminal_stock")

    def test_grouped_reserves_equal_individual_steps(self):
        load, grid, charge, width = (4, 0, 3), 2, 2, 5
        end, start = after_quarter_reserves(load, grid, charge, 150, width)
        actual = 150
        for n, (reserve, delta) in zip(reversed(load), reversed(end), strict=True):
            self.assertEqual((actual, increment(grid-n, charge)), (reserve, delta))
            for _ in range(width):
                actual = max(0, actual-delta)
        self.assertEqual(start, actual)

    def test_future_solar_does_not_change_opening_requirement(self):
        loads = (Q(4), Q(0))
        cap = minimum_cap(loads, PLANT)["with_battery_kW"]
        darkness = ((0,)*90, (0,)*90)
        measured = ((0,)*90, (3000000,)*90)
        worst = causal(Tape(darkness, loads, PLANT), loads, cap, PLANT, 90)
        tape = Tape(measured, loads, PLANT)
        current = causal(tape, loads, cap, PLANT, 90)
        self.assertEqual(current["required_opening_kWh"], worst["required_opening_kWh"])
        self.assertEqual((worst["closing_kWh"], worst["peak_import_kW"]), (Q(1), cap))
        self.assertEqual(current["minimum_reserve_slack_kWh"], Q(0))
        self.assertGreaterEqual(current["import_AC_kWh"], oracle(tape, cap, PLANT)["minimum_total_import_AC_kWh"])


if __name__ == "__main__":
    unittest.main()
