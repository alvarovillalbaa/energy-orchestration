from fractions import Fraction as Q
from random import Random
from types import SimpleNamespace
from unittest import TestCase

from audit import integer_range_max, residual_terms
from interval import rejected_floor, slack_segments
from viability import Block, remaining, suffixes


class RejectionRanges(TestCase):
    def test_nonmonotone_cells_skip_only_the_tail(self):
        cells = [(Q(0), Q(2), 0, -1), (Q(2), Q(4), -6, 2), (Q(4), Q(8), 10, -2)]
        self.assertEqual(rejected_floor(cells, 8, -6), 6)

    def test_absolute_bound_uses_exact_integer_arithmetic(self):
        ceiling = 10**29
        cells = [(Q(0), Q(ceiling), ceiling - 2, -1)]
        self.assertEqual(rejected_floor(cells, ceiling, -2), ceiling - 1)

    def test_integer_knots_use_both_sides_of_a_fractional_break(self):
        terms = [(-2, 11, -4), (-3, -5, 2), (1, 3, 0)]
        self.assertEqual(integer_range_max(5, 0, terms, 1, 8), (5, -25))
        self.assertEqual(integer_range_max(5, 0, terms, 5, 5), (-7, -7))

    def test_physical_ranges_agree_with_level_by_level_enumeration(self):
        rng = Random(263)
        grid = SimpleNamespace(efficiency_num=81, efficiency_den=100)
        for _ in range(80):
            count, cap, ceiling = 5, rng.randrange(1, 30), 15
            observed = [[rng.randrange(20) for _ in range(count)] for _ in range(4)]
            cards = [(sum(values), min(values), max(values), rng.randrange(12)) for values in observed]
            blocks = [Block(count, *card) for card in cards]
            index, n = rng.randrange(len(blocks)), rng.randrange(1, count + 1)
            total = sum(observed[index][-n:])
            state = index, n, total
            values = []
            for level in range(ceiling + 1):
                tape = [b._replace(target=b.target * level) for b in blocks]
                tail = suffixes(tape, cap, grid)[index + 1]
                f = remaining(tape[index], n, total, tail, cap, grid)
                values.append(f.total + f.depletion)
            segments = list(slack_segments(blocks, state, cap, grid, ceiling))
            for left, right, offset, slope in segments:
                for level in range(ceiling + 1):
                    if left <= level <= right:
                        self.assertEqual(offset + slope * level, values[level])
            if values[-1] < 0:
                expected = max(i for i, value in enumerate(values) if value >= 0) + 1
                self.assertEqual(rejected_floor(segments, ceiling, values[-1]), expected)
            baseline, trend, terms = residual_terms(cards, state, count, cap, grid)
            first, last = sorted(rng.choices(range(ceiling + 1), k=2))
            self.assertEqual(integer_range_max(baseline, trend, terms, first, last),
                             (max(values[first:last + 1]), values[last]))
