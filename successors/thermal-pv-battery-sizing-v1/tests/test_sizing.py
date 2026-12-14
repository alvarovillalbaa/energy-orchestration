"""Authored tests for prefix energy, drawdown and a coupled closing floor."""

from fractions import Fraction as Q
from pathlib import Path
from random import Random
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from audit_sizing import audit_requirement, backward
from grid_cap import Plant
from sizing import classify, minimum_design, requirements


PLANT = Plant(*map(Q, (1, 2, 1, 1, 8, 8, 1, 1)))


class SizingTests(unittest.TestCase):
    def test_more_capacity_alone_cannot_supply_the_opening_deficit(self):
        tape = tuple(map(Q, (3, -4, 1)))
        bounds = requirements(tape, Q(0), PLANT)
        design = minimum_design([bounds], PLANT)
        self.assertEqual(design, {"opening_kWh": 3, "capacity_kWh": 4})
        self.assertEqual(bounds["opening_prefix_end"], 1)
        self.assertEqual(bounds["terminal_headroom_kWh"], 1)
        self.assertEqual(classify(bounds, design, PLANT), "opening_and_capacity")
        self.assertFalse(backward(tape, 0, PLANT._replace(capacity=100)))

    def test_storage_can_charge_before_an_internal_drawdown(self):
        bounds = requirements(tuple(map(Q, (-6, 4, -1))), Q(0), PLANT)
        design = minimum_design([bounds], PLANT)
        self.assertEqual(design, {"opening_kWh": 1, "capacity_kWh": 4})
        self.assertEqual(bounds["drawdown_interval"], (1, 2))
        self.assertEqual(classify(bounds, design, PLANT), "capacity_only")

    def test_two_distinct_obstructions_have_no_finite_design(self):
        for tape, label in [((9, -8, -8), "discharge_power"), ((2, -1, 1), "terminal_energy")]:
            with self.subTest(label=label):
                powers = tuple(map(Q, tape))
                bounds = requirements(powers, Q(0), PLANT)
                self.assertIsNone(minimum_design([bounds], PLANT))
                self.assertIsNone(audit_requirement(powers, 0, PLANT, bounds))
                self.assertEqual(bounds["status"], label)

    def test_shared_opening_can_require_more_capacity_than_any_individual_minimum(self):
        one = requirements(tuple(map(Q, (3, -3))), Q(0), PLANT)
        two = requirements(tuple(map(Q, (-3, 2))), Q(0), PLANT)
        self.assertEqual(minimum_design([one], PLANT), {"opening_kWh": 3, "capacity_kWh": 3})
        self.assertEqual(minimum_design([two], PLANT), {"opening_kWh": 1, "capacity_kWh": 3})
        self.assertEqual(minimum_design([one, two], PLANT), {"opening_kWh": 3, "capacity_kWh": 5})

    def test_frontier_matches_backward_feasibility_on_rational_fixtures(self):
        random = Random(51158)
        plant = PLANT._replace(eta_charge=Q(9, 10), eta_discharge=Q(9, 10), charge=Q(3), discharge=Q(3))
        for _ in range(160):
            tape = tuple(Q(random.randrange(-10, 15), 4) for _ in range(random.randrange(1, 10)))
            cap = Q(random.randrange(5), 4)
            bounds = requirements(tape, cap, plant)
            terms = audit_requirement(tape, cap, plant, bounds)
            for opening in map(Q, range(1, 5)):
                candidate = plant._replace(opening=opening, closing=opening)
                for capacity in map(Q, range(int(opening), 9)):
                    feasible = terms is not None and opening >= terms[0] and capacity >= max(terms[1], opening + terms[2])
                    self.assertEqual(backward(tape, cap, candidate._replace(capacity=capacity)), feasible)
