from fractions import Fraction as Q
from itertools import pairwise
import unittest

from frontier import Tape, bounds, point, stock_witness


class FrontierTests(unittest.TestCase):
    def test_fixed_direct_energy_and_capacity_kink(self):
        tape = Tape(2, (10, -8), 6, 1)
        self.assertEqual(point(tape, Q(1, 2)), (7, 10))
        self.assertEqual(point(tape, Q(3, 5)), (8, 0))
        self.assertEqual(point(tape, Q(4, 5)), (8, 0))
        self.assertEqual(stock_witness(tape, Q(1, 2)), 7)

    def test_supports_cover_every_value_for_mixed_flow(self):
        tape = Tape(19, (-5, 12, -7, 2, -4, 18, -19, 2, -2), 11, 1)
        p = [Q(n, 10) for n in range(11)]
        points = [point(tape, x) for x in p]
        for x, (value, slope) in zip(p, points, strict=True):
            self.assertEqual(value, stock_witness(tape, x))
            self.assertTrue(all(b <= value + slope * (y - x) for y, (b, _) in zip(p, points, strict=True)))
        self.assertTrue(all(a[1] >= b[1] for a, b in pairwise(points)))

    def test_difference_bound_checks_interior_tangent_intersection(self):
        def exact(value, slope):
            return {"value": (value, value), "slope": (slope, slope)}
        a = {"mean": exact(0, 8), "matched": exact(0, 10)}
        b = {"mean": exact(8, 8), "matched": exact(6, 0)}
        r = bounds(Q(0), Q(1), a, b)
        self.assertEqual(r["difference_Wh"], [-2, Q(6, 5)])
        self.assertEqual(r["outer_bound_locations"], [1, Q(3, 5)])
