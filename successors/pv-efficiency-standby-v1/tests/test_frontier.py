from fractions import Fraction as Q
import unittest

from audit_frontier import admit_vertex, region, verify_witness
from frontier import separate, slices, solve_polygon


class JointFrontierTests(unittest.TestCase):
    def test_repeated_gain_and_chronology_differ(self):
        tape = [[(10, 0, 1), (0, 6, 1)]]
        days = runs = [(0, 1)]
        point = Q(3, 4), Q(1)
        for repeats, expected in [(False, True), (True, False)]:
            cut = separate(tape, runs, days, point, 1, 14, repeats)
            self.assertEqual(cut is None, expected)
            self.assertEqual(admit_vertex(tape, point, 1, 14, runs, days, repeats), expected)
        self.assertEqual(cut["kind"], "repeated_day_gain")
        verify_witness(tape, cut, runs, days, 14, 1, True)

    def test_arbitrary_order_can_exceed_separate_day_drawdowns(self):
        tape = [[[8,0,1]], [[0,4,1]], [[0,4,1]], [[8,0,1]]]
        days = [(0,2), (2,4)]
        runs = [(0,2), (2,4)]
        point = Q(1), Q(0)
        cut = separate(tape, runs, days, point, 1, 7, True)
        self.assertEqual(cut["kind"], "arbitrary_handoff")
        verify_witness(tape, cut, runs, days, 7, 1, True)
        self.assertTrue(admit_vertex(tape, point, 1, 7, runs, days, False))
        self.assertFalse(admit_vertex(tape, point, 1, 7, runs, days, True))

    def test_continuous_polygon_includes_exact_fractional_boundary(self):
        tape = [[(10,0,1)], [(0,5,1)]]
        days = runs = [(0,2)]
        eta, watts = (Q(1,2), Q(1)), (Q(0), Q(5))
        run = lambda pt: separate(tape, runs, days, pt, 1, 7, True)
        result = solve_polygon(eta, watts, run)
        bound = slices(eta, watts, result["cuts"], [Q(3,4)], [Q(1)])
        self.assertEqual(bound["max_standby_W"], {"3/4": Q(5,4)})
        self.assertEqual(bound["min_efficiency"], {"1": Q(7,10)})
        self.assertEqual(set(result["vertices"]), region([r["line"] for r in result["cuts"]], (eta, watts)))


if __name__ == "__main__":
    unittest.main()
