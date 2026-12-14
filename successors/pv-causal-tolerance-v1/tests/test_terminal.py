from fractions import Fraction as Q
from functools import cache
from itertools import accumulate, product
from types import SimpleNamespace
from unittest import TestCase

from audit_tolerance import clipped_band
from terminal import Support, combine, frontier, modes, opening_band, replay
from viability import Block, certificate, increment


class TerminalToleranceTests(TestCase):
    def test_clipping_can_force_a_shortfall_even_with_all_surplus_allowed(self):
        support = Support(9, 10, 8, 4)
        self.assertEqual(frontier(support, 10), (3, 4))
        self.assertEqual(modes(support, 10)["symmetric"]["allowance_units"], (3, 3))
        self.assertIsNone(modes(support, 10)["surplus_only"])
        self.assertIsNone(clipped_band(support, 10, 2, 10))
        self.assertEqual(clipped_band(support, 10, 3, 10), (9, 9))

    def test_common_opening_can_require_extra_tolerance_without_continuation_conflict(self):
        first = Support(0, 3, 0, 0)
        last = Support(7, 9, 5, 0)
        self.assertEqual(opening_band(first, 10, 0, 0), (0, 3))
        self.assertEqual(opening_band(last, 10, 0, 0), (7, 9))
        cohort = modes(combine([first, last]), 10)
        self.assertEqual(cohort["symmetric"], {"allowance_units": (4, 4), "opening_band_units": (7, 7)})
        self.assertIsNone(cohort["surplus_only"])

    def test_piecewise_clipping_matches_closed_form_on_small_lattice(self):
        capacity = 6
        for a, h, e, g in product(range(capacity + 1), repeat=4):
            support = Support(a, h, e, g)
            for below, above in product(range(capacity + 1), repeat=2):
                self.assertEqual(opening_band(support, capacity, below, above),
                                 clipped_band(support, capacity, below, above))

    def test_terminal_bands_match_an_exact_finite_online_game(self):
        grid = SimpleNamespace(efficiency_num=1, efficiency_den=2, energy_units_per_Wh=1)
        cap, capacity = 3, 4
        blocks = [Block(1, 3, 3, 3, 0), Block(2, 2, 0, 2, 1)]
        paths = tuple((3, x, 2 - x) for x in range(3))
        increments = [[increment(p, t, cap, grid) for p, t in zip(path, (0, 1, 1), strict=True)] for path in paths]
        old_band = (-min(a for path in increments for a in accumulate(path, initial=0)),
                    capacity + min(a for path in increments for a in accumulate(reversed(path), initial=0)))
        tails, _, _, weak, edge = certificate(blocks, cap, capacity, old_band, grid)
        support = Support(*old_band, edge[0], max(0, -weak[0]))
        self.assertEqual(support.terminal_width, 1)

        def possible(start, below, above):
            @cache
            def game(suffixes, stock):
                if not suffixes[0]:
                    return max(0, start - below) <= stock <= min(capacity, start + above)
                target = (0, 1, 1)[3 - len(suffixes[0])]
                for p in {t[0] for t in suffixes}:
                    a = increment(p, target, cap, grid)
                    remaining = tuple(row[1:] for row in suffixes if row[0] == p)
                    low = stock + min(a, 0)
                    high = min(capacity, stock + a)
                    if not any(game(remaining, n) for n in range(max(0, low), high + 1)):
                        return False
                return True

            return game(paths, start)

        for below, above in product(range(capacity + 1), repeat=2):
            band = opening_band(support, capacity, below, above)
            allowed = [s for s in range(capacity + 1) if possible(s, below, above)]
            self.assertEqual(allowed, list(range(band[0], band[1] + 1)) if band else [])
            for start, path in product(allowed, paths):
                observed = replay(blocks, path, tails, start, (below, above), capacity, cap, grid)
                self.assertGreaterEqual(observed["closing_Wh"], Q(start - below))
                self.assertLessEqual(observed["closing_Wh"], Q(start + above))
