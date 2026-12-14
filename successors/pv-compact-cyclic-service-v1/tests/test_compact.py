from itertools import permutations, product
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from audit_compact import actual_metrics, independent_extremes
from compact import decode
from run_compact import Grid, cases
from robust import evaluate


class CompactServiceTests(unittest.TestCase):
    def test_fixed_extrema_and_half_open_band(self):
        self.assertEqual(decode([7, 0, 4, [[0, 1, 1], [1, 1, 2]]], 4, 2, 4)[1][2],
                         ((1, 0, 0, 0), (1, 4, 4, 4), (1, 1, 0, 1), (1, 2, 2, 3)))
        with self.assertRaisesRegex(ValueError, "band is realizable"):
            decode([7, 0, 4, [[0, 1, 2], [1, 1, 1]]], 4, 2, 4)
        with self.assertRaisesRegex(ValueError, "reconcile"):
            decode([8, 0, 4, [[0, 1, 1], [1, 1, 2]]], 4, 2, 4)

    def test_constant_block(self):
        self.assertEqual(decode([8, 2, 2, []], 4, 2, 4)[1][1:], (((4, 8, 2, 2),),) * 2)
        with self.assertRaisesRegex(ValueError, "constant quarter"):
            decode([8, 2, 2, [[1, 1, 2]]], 4, 2, 4)

    def test_sharp_worst_case_by_exhaustive_integer_profiles(self):
        summaries = ([7, 0, 4, [[0, 1, 1], [1, 1, 2]]], [9, 0, 4, [[1, 2, 5]]])
        decoded = [decode(row, 4, 2, 4) for row in summaries]
        grid = Grid(1, 4, 10, 3, 4)
        rows = [(6, total, groups) for total, groups in decoded]
        expected_sets = [
            sorted({order for order in permutations(actual) if sum(order) == row[0]})
            for row, actual in zip(summaries, ((0, 1, 2, 4), (0, 2, 3, 4)), strict=True)]
        arm = cases(rows, grid)[2]
        claims = evaluate(arm, 1, 8, grid)
        indep = actual_metrics(cases(rows, grid, independent_extremes)[2], 1, 8, grid)
        self.assertEqual(claims, indep)
        points = []
        for a, b in product(*expected_sets):
            d = [p * 4 - 6 for p in (*a, *b)]
            steps = [4 * x if x < 0 else 3 * min(x, 8) for x in d]
            worst = max(0, *(-sum((steps * 2)[i:i + k]) for i in range(8) for k in range(1, 9)))
            points.append((sum(steps), worst, -min(d)))
        self.assertEqual(claims, (min(x[0] for x in points), max(x[1] for x in points), max(x[2] for x in points)))


if __name__ == "__main__":
    unittest.main()
