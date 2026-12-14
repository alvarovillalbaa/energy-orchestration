from fractions import Fraction as Q
from itertools import permutations, product
from pathlib import Path
import sys
import unittest


sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from audit_carryover import affine_run, explicit_days
from carryover import Day, condition, contiguous, daily, maximize
from run_carryover import compact


class CarryoverTests(unittest.TestCase):
    def test_daily_gates_match_native_permutations(self):
        grid = compact.Grid(100, 3, 10, 81, 100)
        blocks = [(4, ((1, 2), (9, 1))), (3, ((0, 1), (9, 2))), (5, ((4, 2), (8, 1)))]
        limit = 4
        histories = []
        for tape in product(*(set(permutations([power for power, n in powers for _ in range(n)]))
                              for _, powers in blocks)):
            intervals = [p - target for (target, _), row in zip(blocks, tape, strict=True) for p in row]
            delta = [p * 100 if p < 0 else min(p, limit) * 81 for p in intervals]
            histories.append(Day(max(-sum(delta[:j]) for j in range(len(delta) + 1)),
                                 max(-sum(delta[i:]) for i in range(len(delta) + 1)),
                                 sum(delta),
                                 max(-sum(delta[i:j]) for i in range(len(delta) + 1) for j in range(i, len(delta) + 1)),
                                 max(0, -min(intervals))))
        expected = Day(*(min(values) if i == 2 else max(values) for i, values in enumerate(zip(*histories))))
        self.assertEqual(daily(blocks, 1, limit, grid), expected)
        self.assertEqual(explicit_days(blocks, 1, limit, grid), expected)

    def test_finite_subsidy_and_arbitrary_depletion(self):
        days = {"a": Day(3, 3, -3, 3, 3), "b": Day(4, 4, 0, 4, 4)}
        runs = [["a", "b"]]
        self.assertEqual(condition(days, runs, 4, 12, Q(1, 2), "observed_runs"), (None, [11]))
        self.assertEqual(affine_run(runs[0], days, Q(12), Q(1, 2)), (11, None))
        self.assertEqual(condition(days, runs, 4, 12, Q(1, 2), "arbitrary_repetition"),
                         ("arbitrary_replenishment", None))
        self.assertEqual(condition(days, runs, 4, 10, Q(1, 2), "observed_runs"),
                         ("observed_carryover", None))

    def test_zero_retention_and_gap_reset(self):
        days = {"2023-06-01": Day(2, 0, 6, 2, 2), "2023-06-03": Day(1, 1, 0, 1, 1)}
        runs = contiguous(days)
        self.assertEqual(runs, [["2023-06-01"], ["2023-06-03"]])
        self.assertEqual(condition(days, runs, 4, 6, 0, "observed_runs"), (None, [2, 1]))
        self.assertEqual(condition(days, [list(days)], 4, 6, 0, "observed_runs"),
                         ("observed_carryover", None))
        self.assertEqual(condition(days, runs, 4, 6, 0, "arbitrary_repetition"),
                         ("arbitrary_capacity_handoff", None))

    def test_search_checks_the_adjacent_grid_point(self):
        check = lambda step: (None, [Q(step)]) if step <= 4 else ("capacity", None)
        self.assertEqual(maximize(check, 10), (4, [4], "capacity"))
