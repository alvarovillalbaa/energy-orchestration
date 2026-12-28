from collections import namedtuple
from itertools import product
from unittest import TestCase

from opening import evaluate, limits, maximum, minimum_loss


Grid = namedtuple("Grid", "efficiency_num efficiency_den")


def dispatch(changes, stock, capacity):
    levels = {stock}
    for change in changes:
        levels = {level + step for level in levels for step in range(min(0, change), change + 1)
                  if 0 <= level + step <= capacity}
    return stock in levels


class OpeningTests(TestCase):
    def test_profile_specific_opening_can_exist_without_common_stock(self):
        # One block can put a two-unit loss before or after the two-unit gain.
        blocks = [(2, ((0, 1), (4, 1)))]
        facts = evaluate(blocks, 1, 6, Grid(1, 1))
        self.assertEqual(limits(facts, 6, 3), ((2, 1), ["empty_opening_band"]))
        self.assertTrue(dispatch([-2, 2], 2, 3))
        self.assertTrue(dispatch([2, -2], 1, 3))

    def test_exact_band_against_exhaustive_paths_and_dispatches(self):
        specs = ((5, 0, 4), (7, 1, 4), (4, 0, 3))
        targets = (2, 1, 2)
        options, bursts = [], []
        for target, (total, lo, hi) in zip(targets, specs):
            options.append([p for p in product(range(lo, hi + 1), repeat=3) if sum(p) == total])
            room, groups = total - 3*lo, []
            for _ in range(3):
                add = min(hi-lo, room)
                groups.append((lo+add, 1))
                room -= add
            bursts.append((target, groups))
        for gate, capacity in ((3, 5), (8, 5), (8, 8)):
            facts = evaluate(bursts, 1, gate, Grid(1, 1))
            all_changes = []
            for tape in product(*options):
                changes = [p-t for block, t in zip(tape, targets) for p in block]
                all_changes.append((max(0, -min(changes)), [min(gate, x) for x in changes]))
            for stock in range(capacity + 1):
                seen = all(p <= gate and dispatch(path, stock, capacity) for p, path in all_changes)
                self.assertEqual(not limits(facts, gate, capacity, stock)[1], seen)

    def test_monotone_service_and_cohort_search(self):
        self.assertEqual(maximum(lambda i: i > 4, 10), 4)
        self.assertEqual(maximum(lambda i: False, 10), 10)
        self.assertEqual(minimum_loss(lambda i: (i >= 6, {}), 10), 6)
        self.assertEqual(minimum_loss(lambda i: (True, {}), 10), 0)
