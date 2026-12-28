from itertools import product
import unittest

from commitment import commitment, dispatch, opening_limits, supports
from audit import backwards


class CommitmentTests(unittest.TestCase):
    def test_interval_matches_all_small_periodic_dispatches(self):
        cap = 3
        for changes in product(range(-2, 3), repeat=3):
            tape = [(max(change, 0), max(-change, 0)) for change in changes]
            allowed = opening_limits(tape, 1, 3, cap, 1, 1)
            self.assertEqual(allowed, backwards(changes, cap))
            for start in range(cap + 1):
                reachable = {start}
                for change in changes:
                    if change < 0:
                        reachable = {x + change for x in reachable if x + change >= 0}
                    else:
                        reachable = {x + add for x in reachable for add in range(min(change, cap - x) + 1)}
                self.assertEqual(start in reachable, supports(allowed, start))

    def test_opening_can_fail_despite_nondepleting_daily_energy(self):
        tape = [(0, 2), (5, 0), (0, 2)]
        self.assertEqual(opening_limits(tape, 1, 6, 5, 1, 1), (2, 3))
        self.assertIsNone(opening_limits(tape, 1, 1, 5, 1, 1))

    def test_greedy_reports_service_shortage_without_negative_stock(self):
        tape = [(0, 4), (4, 0)]
        result = dispatch(tape, 1, 1, 3, 10, 1, 2)
        self.assertEqual((result["unmet"], result["closing"]), (7, 3))
        self.assertEqual(result["curtailed_numerator"], 1)

    def test_selects_largest_supported_historical_level(self):
        days = {"a": 70, "b": 60, "c": 50}
        report = commitment(days, 1, 100, 10, 2, lambda day, level: (0, 1) if level <= days[day] else None)
        self.assertEqual(report, (60, 2, 1))


if __name__ == "__main__":
    unittest.main()
