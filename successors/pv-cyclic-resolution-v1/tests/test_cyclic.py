from fractions import Fraction as Q
from itertools import product
import unittest

from audit import backward_need
from cyclic import Grid, capacity, greedy_witness, maximize, tape


class CyclicTests(unittest.TestCase):
    def test_wraparound_requires_more_than_ordinary_drawdown(self):
        grid = Grid(1, 1, 3600, 1, 1)
        cycle = [(0, 2), (4, 0), (0, 2)]
        self.assertEqual(capacity(cycle, 1, 9, 1, grid).required, 4)
        self.assertEqual(backward_need([-2, 4, -2]), 4)

    def test_exact_two_pass_bound_and_periodic_stock_for_small_cycles(self):
        grid = Grid(1, 1, 3600, 1, 1)
        for levels in product(range(-2, 3), repeat=4):
            pairs = [(max(0, x), max(0, -x)) for x in levels]
            result = capacity(pairs, 1, 3, 1, grid)
            if sum(levels) < 0:
                self.assertIsNone(result.required)
            else:
                self.assertEqual(result.required, backward_need(levels))
                witness = greedy_witness(pairs, 1, 1, Q(result.required, 1000), 1, grid, result)
                self.assertGreaterEqual(witness["opening_Wh"], 0)

    def test_next_grid_point_blocked_by_daily_replenishment(self):
        grid = Grid(10, 1, 3600, 1, 2)
        power = [(20, 0), (0, 2)]
        best, feasible, blocked, *_ = maximize(power, 1, Q(1), 1, grid)
        self.assertEqual(best, 5)
        self.assertEqual(feasible.total, 0)
        self.assertLess(blocked.total, 0)

    def test_both_resolutions_preserve_energy_and_target(self):
        grid = Grid(10, 2, 10, 81, 100)
        fine, coarse = tape([3, 1, 2, 0], [2, 0], grid)
        self.assertEqual(sum(g for g, _ in fine), 2 * sum(g for g, _ in coarse))
        self.assertEqual(sum(t for _, t in fine), 2 * sum(t for _, t in coarse))
        self.assertEqual([t for _, t in coarse], [2, 4])
        self.assertEqual(max(t for _, t in coarse), 4)


if __name__ == "__main__":
    unittest.main()
