from fractions import Fraction as Q
from itertools import product
import unittest

from audit import backward
from policy import select, terminal


class PolicyTests(unittest.TestCase):
    def test_terminal_fraction_and_rounding(self):
        self.assertEqual([terminal(15, 6, Q(x, 4)) for x in range(5)], [6, 9, 11, 13, 15])
        self.assertEqual(terminal(0, 6, Q(1)), 6)

    def test_selection_respects_complete_days_before_energy(self):
        stats = {("1", 13): {"delivered_Wh": 20, "unmet_Wh": 0, "full_service_and_reserve": 3},
                 ("0", 13): {"delivered_Wh": 40, "unmet_Wh": 2, "full_service_and_reserve": 2},
                 ("1/2", 14): {"delivered_Wh": 30, "unmet_Wh": 0, "full_service_and_reserve": 3}}
        self.assertEqual(select(stats, ("1", 13)), ("1/2", 14))

    def test_ties_prefer_smaller_shortfall_then_support_and_restore(self):
        common = {"delivered_Wh": 10, "unmet_Wh": 1, "full_service_and_reserve": 4}
        keys = [("0", 14), ("1/2", 14), ("1", 13), ("1", 14)]
        stats = dict.fromkeys(keys, common)
        stats["1", 14] = {**common, "unmet_Wh": 2}
        self.assertEqual(select(stats, ("1", 13)), ("1/2", 14))

    def test_reverse_bounds_match_exhaustive_greedy_storage(self):
        for changes in product(range(-2, 3), repeat=3):
            tape = [(max(x, 0), -min(x, 0), 1) for x in changes]
            certified = backward(tape, 1, 1, 2, 4, Q(1))
            for opening, floor in product(range(5), repeat=2):
                stock = opening
                possible = True
                for x in changes:
                    stock = min(4, stock + x)
                    possible &= stock >= 0
                upper_holds = certified is not None and floor <= certified[2]
                verdict = upper_holds and opening >= max(certified[0], floor - certified[1])
                self.assertEqual(verdict, possible and stock >= floor)
