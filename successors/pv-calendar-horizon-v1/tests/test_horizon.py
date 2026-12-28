from fractions import Fraction as Q
import unittest

from audit_horizon import safe_for, verify_failure
from horizon import predecessors, shortest, supports


class HorizonTests(unittest.TestCase):
    def test_calendar_gaps_and_stable_minima(self):
        ranges = supports([3, 4, 9, 11], 2)
        self.assertEqual(ranges, [(0, 2), (0, 2), (2, 4), (2, 4)])
        self.assertEqual(list(predecessors([8, 1, 3, 3], ranges)), [1, 1, 2, 2])

    def test_negative_gain_accumulates_at_unit_retention(self):
        days = [tuple(map(Q, (2, -1, 9)))]
        out = shortest(days, Q(10), Q(1), [(0, 1)], 12)
        self.assertEqual(out["first_failure_day"], 10)
        self.assertEqual(out["profile_path"], [0] * 10)
        self.assertEqual(verify_failure(out, days, Q(10), Q(1), [(0,)], 12), 10)

    def test_radius_allows_immediate_handoff_failure(self):
        days = [tuple(map(Q, (0, 0, 3))), tuple(map(Q, (4, 2, 10)))]
        self.assertEqual(shortest(days, Q(10), Q(1), supports([1, 3], 1), 10)["status"], "through_limit")
        result = shortest(days, Q(10), Q(1), supports([1, 3], 2), 10)
        self.assertEqual(result["profile_path"], [0, 1])
        self.assertEqual(result["failure_opening_Wh"], 3)

    def test_exact_fractional_retention(self):
        days = [tuple(map(Q, (2, 0, 6)))]
        retention = Q(2, 3)
        out = shortest(days, Q(6), retention, [(0, 1)], 4)
        self.assertEqual(out["failure_opening_Wh"], Q(16, 9))
        self.assertTrue(safe_for(days, Q(6), retention, [(0,)], 3))
        self.assertFalse(safe_for(days, Q(6), retention, [(0,)], 4))

    def test_a_later_failure_claim_does_not_pass(self):
        days = [tuple(map(Q, (2, -1, 9)))]
        report = {"first_failure_day": 11, "profile_path": [0] * 11, "failure_opening_Wh": 0,
                  "required_opening_Wh": 2}
        with self.assertRaisesRegex(ValueError, "witness succeeds on each earlier day"):
            verify_failure(report, days, Q(10), Q(1), [(0,)], 12)


if __name__ == "__main__":
    unittest.main()
