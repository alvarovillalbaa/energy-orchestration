from collections import namedtuple
from datetime import date, datetime, timedelta
from fractions import Fraction as Q
import unittest

from chronology import connect, observed_midnight
from sweep import segment


Tape = namedtuple("Tape", "direct transfers capacity wh_scale")


class MidnightTests(unittest.TestCase):
    def test_only_full_observed_blocks_enter_the_tape(self):
        day = date(2023, 7, 2)
        row = observed_midnight(day, [1] * 60, [2] * 36)
        self.assertEqual(row.at, datetime(2023, 7, 2))
        self.assertEqual((row.past, row.target), ((1,) * 30, (2,) * 30))
        self.assertIsNone(observed_midnight(day, [None] + [1] * 29, [2] * 30))
        self.assertIsNone(observed_midnight(day, [1] * 30, [2] * 29))

    def test_stock_passes_only_across_identical_boundary_times(self):
        midnight = datetime(2023, 7, 2)
        self.assertTrue(connect(midnight, midnight))
        self.assertFalse(connect(midnight - timedelta(minutes=5), midnight))

    def test_stock_and_support_rebase_on_new_segment_units(self):
        _, _, end = segment(Tape(0, (1,), 12, 3), Q(9, 10), (Q(0), Q(0)))
        self.assertEqual(end, (Q(3, 10), Q(1, 3)))
        with_stock = segment(Tape(0, (-4,), 9, 2), Q(9, 10), end)
        self.assertEqual(with_stock, (Q(3, 10), Q(1, 3), (0, 0)))
        self.assertEqual(segment(Tape(0, (-4,), 9, 2), Q(9, 10), (Q(0), Q(0)))[0], 0)

    def test_carry_value_limited_by_demand(self):
        self.assertEqual(segment(Tape(0, (-3,), 24, 12), Q(9, 10), (Q(1, 2), Q(0))),
                         (Q(1, 4), 0, (Q(1, 4), 0)))
