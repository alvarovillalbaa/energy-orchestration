from fractions import Fraction as Q
import unittest

from dispatch import energy_matched, score


class ServiceTests(unittest.TestCase):
    def test_power_limited_charging_cannot_repair_a_previous_shortfall(self):
        result = score([[0, 3_000_000, 0]], [Q(1_000_000)], 100, 1000)
        self.assertEqual(result["served_Wh"], Q(181, 36))
        self.assertEqual(result["battery_output_Wh"], Q(9, 4))
        self.assertEqual(result["spill_Wh"], Q(25, 9))
        self.assertEqual(result["terminal_stock_Wh"], 0)

    def test_capacity_limited_fractional_charge_and_discharge(self):
        result = score([[3_000_000], [0]], [Q(0), Q(1_000_000)], 1, 3000)
        self.assertEqual(result["battery_output_Wh"], Q(9, 10))
        self.assertEqual(result["loss_Wh"], Q(19, 90))
        self.assertEqual(result["spill_Wh"], Q(65, 9))

    def test_discharge_power_and_terminal_stock(self):
        result = score([[2_000_000, 2_000_000], [0]], [Q(0), Q(2_000_000)], 50, 1000)
        self.assertEqual(result["served_Wh"], Q(25, 9))
        self.assertEqual(result["terminal_stock_Wh"], Q(155, 81))

    def test_whole_chain_scale_preserves_total_and_zero_chain(self):
        self.assertEqual(energy_matched([Q(1), Q(4)], [Q(1), Q(3)]), (Q(5, 4), [Q(5, 4), Q(15, 4)]))
        self.assertEqual(energy_matched([0], [0]), (1, [0]))
