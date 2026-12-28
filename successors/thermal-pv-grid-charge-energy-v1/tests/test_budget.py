from itertools import product
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from audit_budget import backward_slot
from budget import minimum_paid


def enumerate_costs(tape, opening, capacity, closing):
    costs = {opening: 0}
    for free, available in tape:
        next_costs = {}
        for stock, cost in costs.items():
            for renewal in (range(free + 1) if free >= 0 else (free,)):
                for purchase in range(available + 1):
                    end = stock + renewal + purchase
                    if 0 <= end <= capacity:
                        next_costs[end] = min(next_costs.get(end, cost + purchase), cost + purchase)
        costs = next_costs
    return min((cost for stock, cost in costs.items() if stock >= closing), default=None)


class GridBudgetTest(unittest.TestCase):
    def test_free_charge_before_grid_and_required_terminal_inventory(self):
        self.assertEqual(minimum_paid([(0, 10), (5, 0), (-6, 0)], 1, 1, 8), (0, 1))

    def test_paid_energy_penalty_carries_across_capacity_clipping(self):
        self.assertEqual(minimum_paid([(0, 4), (-4, 0), (0, 4), (-4, 0)], 0, 0, 4), (0, 8))

    def test_both_exact_solvers_match_every_integer_dispatch(self):
        steps = ((-2, 0), (-1, 0), (0, 0), (0, 2), (1, 0), (1, 2), (2, 1))
        capacity = 3
        for tape, closing in product(product(steps, repeat=3), range(capacity + 1)):
            for opening in range(capacity + 1):
                expected = enumerate_costs(tape, opening, capacity, closing)
                if expected is None:
                    with self.assertRaises(ValueError):
                        minimum_paid(tape, opening, closing, capacity)
                else:
                    reserve, paid = minimum_paid(tape, opening, closing, capacity)
                    self.assertEqual(paid, expected)
                    r = hinge = closing
                    constant = 0
                    for free, room in reversed(tape):
                        r, hinge, constant = backward_slot(r, hinge, constant, free, room, capacity)
                    self.assertEqual(reserve, r)
                    self.assertEqual(constant + max(0, hinge - opening), expected)
