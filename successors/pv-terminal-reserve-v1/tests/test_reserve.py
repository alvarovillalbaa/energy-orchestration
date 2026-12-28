from fractions import Fraction as Q
from itertools import product
import unittest

from audit import required_opening
from reserve import closing_bounds


class ReserveTests(unittest.TestCase):
    def test_closing_floor_can_use_opening_excess(self):
        result = closing_bounds([(0, 4), (3, 1)], 1, 10, 10, 1, 1)
        self.assertTrue(result.serves(5, 3))
        self.assertFalse(result.serves(5, 5))
        self.assertFalse(result.serves(3, 0))

    def test_charge_spill_limits_the_terminal_stock_even_when_net_positive(self):
        result = closing_bounds([(9, 0), (0, 4)], 1, 10, 5, 1, 1)
        self.assertTrue(result.serves(5, 1))
        self.assertFalse(result.serves(5, 2))

    def test_refuse_power_or_intra_day_capacity_breach(self):
        self.assertIsNone(closing_bounds([(0, 4)], 1, 3, 10, 1, 1))
        self.assertIsNone(closing_bounds([(0, 4), (0, 4)], 1, 5, 6, 1, 1))

    def test_exhaustive_short_traces_match_backward_requirement(self):
        for increments in product(range(-3, 4), repeat=3):
            tape = [(max(v, 0), max(-v, 0)) for v in increments]
            forward = closing_bounds(tape, 1, 3, 5, 2, 3)
            audit_tape = [(g, b, 1) for g, b in tape]
            for floor in range(6):
                need = required_opening(audit_tape, 1, 1, 3, 5, Q(2, 3), floor)
                for opening in range(6):
                    covered = forward is not None and forward.serves(opening, floor)
                    self.assertEqual(covered, need is not None and opening >= need)
