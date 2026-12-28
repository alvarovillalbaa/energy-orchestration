from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from study import energy_total


def witness(values): return {'quarters': [{'action': {'imported_kw': value}} for value in values]}


class ExactObjectiveControls(unittest.TestCase):
    def test_integer_zero_does_not_promote_rational_sum(self):
        total = energy_total(witness([Q(1, 3), 0, Q(2, 7), 0]))
        self.assertIs(type(total), Q)
        self.assertEqual(total, Q(13, 84))

    def test_integer_power_and_empty_identity_are_exact(self):
        self.assertEqual(energy_total(witness([1, 0, 2])), Q(3, 4))
        self.assertIs(type(energy_total(witness([]))), Q)

    def test_float_including_zero_is_rejected(self):
        for value in [0., .25, float('nan'), float('inf')]:
            with self.assertRaises(ValueError): energy_total(witness([Q(1), value]))

    def test_boolean_is_not_an_exact_power_record(self):
        with self.assertRaises(ValueError): energy_total(witness([False]))


if __name__ == '__main__': unittest.main()
