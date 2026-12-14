from fractions import Fraction as Q
from itertools import accumulate
from types import SimpleNamespace
from unittest import TestCase

from audit_carry import check_any_order, check_chronological
from carry import Stock, chronological, consecutive, invariant, least_reduction, replay
from viability import Block, increment


class CarryTests(TestCase):
    def test_minimum_opening_accounts_for_more_than_the_next_day(self):
        stock = {"a": Stock(1, 10, 1), "b": Stock(2, 10, 1), "c": Stock(8, 10, 0)}
        dates = [["a", "b", "c"]]
        needs, failures = chronological(stock, dates)
        self.assertEqual(failures, [])
        self.assertEqual(needs, {"a": (6, 7), "b": (7, 8), "c": (8, 0)})
        self.assertEqual(check_chronological({"feasible": True, "blocking_handoffs": []}, stock, dates, 10), (True, needs))

    def test_observed_order_can_pass_with_a_two_day_arbitrary_counterexample(self):
        stock = {"a": Stock(1, 5, 3), "b": Stock(7, 10, 1), "c": Stock(4, 8, 3)}
        _, failures = chronological(stock, [["a", "b", "c"]])
        self.assertEqual(failures, [{"date": "a", "needed_terminal_units": 7, "reachable_terminal_floor_units": 5}])
        _, flipped = chronological(stock, [["b", "a", "c"]])
        self.assertFalse(flipped)
        case = invariant(stock)
        self.assertFalse(case["feasible"])
        self.assertFalse(check_any_order(case, stock, 10)[0])

    def test_causal_maximum_charge_realizes_the_worst_end_stock_envelope(self):
        grid = SimpleNamespace(efficiency_num=1, efficiency_den=2, energy_units_per_Wh=1)
        capacity, cap = 5, 3
        blocks = [Block(1, 3, 3, 3, 0), Block(2, 2, 0, 2, 1)]
        possibilities = [(3, x, 2 - x) for x in range(3)]
        changes = [[increment(x, target, cap, grid) for x, target in zip(path, (0, 1, 1), strict=True)]
                   for path in possibilities]
        prefix = -min(k for values in changes for k in accumulate(values, initial=0))
        headroom = capacity + min(k for values in changes for k in accumulate(reversed(values), initial=0))
        net = min(map(sum, changes))
        for start in range(prefix, capacity + 1):
            reached = [replay(blocks, path, start, capacity, cap, grid) for path in possibilities]
            self.assertEqual(min(x for x, _ in reached), min(start + net, headroom))
            for ending, ledger in reached:
                self.assertEqual(Q(ending), ledger["closing_Wh"])

    def test_exact_reduction_search_and_calendar_boundary(self):
        self.assertEqual(least_reduction(11, lambda x: x >= 9), 9)
        self.assertEqual(least_reduction(0, lambda _: True), 0)
        self.assertEqual(consecutive(("2023-07-30", "2023-07-31", "2023-08-01", "2023-08-03")),
                         [["2023-07-30", "2023-07-31", "2023-08-01"], ["2023-08-03"]])
