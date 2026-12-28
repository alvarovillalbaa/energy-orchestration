from collections import namedtuple
from itertools import product
from unittest import TestCase

from robust import evaluate, extreme_counts, gates, optimize


Grid = namedtuple("Grid", "efficiency_num efficiency_den fraction_steps")


def possible(total, lo, hi):
    return [p for p in product(range(lo, hi + 1), repeat=3) if sum(p) == total]


class RobustPVTests(TestCase):
    def test_exact_box_extremes_and_degenerate_interval(self):
        self.assertEqual(extreme_counts(12, 2, 5, 3), ((2, 1), (5, 2)))
        self.assertEqual(extreme_counts(11, 2, 5, 3), ((2, 1), (4, 1), (5, 1)))
        self.assertEqual(extreme_counts(12, 4, 4, 3), ((4, 3),))
        with self.assertRaises(ValueError):
            extreme_counts(13, 4, 4, 3)

    def test_bounds_equal_exhaustive_circular_interval_enumeration(self):
        specs = ((4, 0, 4), (8, 1, 4), (5, 0, 4))
        targets = (2, 1, 3)
        grid = Grid(2, 3, 3)
        blocks = [(target, extreme_counts(*spec, 3)) for target, spec in zip(targets, specs)]
        source = list(product(*(possible(*spec) for spec in specs)))
        for level, cap in product(range(4), (2, 6)):
            observed = []
            for tape in source:
                mismatch = [p - level * t for values, t in zip(tape, targets) for p in values]
                increments = [3 * x if x < 0 else 2 * min(x, cap) for x in mismatch]
                n = len(increments)
                cyclic = increments * 2
                need = max(-sum(cyclic[i:i+k]) for i in range(n) for k in range(n + 1))
                observed.append((sum(increments), need, max(0, -min(mismatch))))
            net = min(x[0] for x in observed)
            expected = (net, max(x[1] for x in observed) if net >= 0 else None, max(x[2] for x in observed))
            self.assertEqual(evaluate(blocks, level, cap, grid), expected)

    def test_monotone_search_reports_blocked_next_fraction(self):
        grid = Grid(1, 1, 10)
        cards = [(3, ((23, 3),)), (1, ((20, 3),))]
        level, yes, no = optimize(cards, 100, 50, grid)
        self.assertEqual(level, 10)
        self.assertFalse(gates(yes, 100, 50))
        self.assertIsNone(no)
        level, yes, no = optimize(cards, 100, 10, grid)
        self.assertEqual(level, 8)
        self.assertFalse(gates(yes, 100, 10))
        self.assertEqual(gates(no, 100, 10), ["capacity"])
