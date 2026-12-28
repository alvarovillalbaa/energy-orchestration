"""Invented profiles for varying start boundaries and reachable stock."""

from fractions import Fraction as Q
from pathlib import Path
from random import Random
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from audit_preparation import forward_capacities, reachable
from grid_cap import Plant
from prepare import capacities, ranges, starts
from run_preparation import expand


PLANT = Plant(*map(Q, (1, 2, 1, 1, 5, 5, 1, 1)))


class PreparationTests(unittest.TestCase):
    def test_more_lead_can_add_infeasible_load(self):
        tape = tuple(map(Q, (2, -3, 1)))
        result = capacities(tape, Q(0), PLANT, Q(2), Q(2))
        self.assertEqual(result, [None, 3, None, None])
        self.assertEqual(starts(result), [1])
        self.assertEqual(starts(result, 2), [])
        self.assertEqual(reachable(tape[1:], 0, PLANT, 3), (0, 2))

    def test_late_empty_suffix_accepts_the_original_stock(self):
        values = capacities(tuple(map(Q, (-5, 6))), Q(0), PLANT, Q(1), Q(2))
        self.assertEqual(values, [None, None, 2])
        self.assertEqual(expand(list(ranges(values))), values)

    def test_extra_capacity_never_repairs_an_opening_energy_shortfall(self):
        tape = tuple(map(Q, (2, -4)))
        result = capacities(tape, Q(0), PLANT, Q(2), Q(30))
        self.assertEqual(result, [None, 30, None])

    def test_backwards_and_forward_proofs_agree(self):
        random = Random(589093)
        plant = PLANT._replace(eta_charge=Q(9, 10), eta_discharge=Q(9, 10))
        for _ in range(150):
            tape = tuple(Q(random.randrange(-12, 25), 4) for _ in range(random.randrange(1, 12)))
            target = Q(random.randrange(4, 18), 4)
            cap = Q(random.randrange(5), 4)
            floor = max(target, Q(2))
            got = capacities(tape, cap, plant, target, floor)
            self.assertEqual(got, forward_capacities(tape, cap, plant, target, floor))
            self.assertEqual(expand(list(ranges(got))), got)
            for start, capacity in enumerate(got):
                possible = reachable(tape[start:], cap, plant, capacity if capacity is not None else Q(200))
                self.assertEqual(possible is not None and possible[0] <= target <= possible[1], capacity is not None)
