from fractions import Fraction as Q
from itertools import accumulate, product
from types import SimpleNamespace
import unittest

from audit_standby import independent_day
from run_standby import assess
from standby import Envelope, envelope, expense, lattice_minimum, measured_day


class StandbyTests(unittest.TestCase):
    def test_sharp_envelope_matches_small_adversarial_sequences(self):
        blocks = [(4, ((2, 1), (4, 1), (6, 1))), (3, ((1, 1), (2, 1), (5, 1)))]
        groups = [
            [t for t in product(range(lo, hi+1), repeat=3) if sum(t) == total]
            for lo, hi, total in ((2, 6, 12), (1, 5, 8))
        ]
        cap, capacity = 6, 14
        grid = SimpleNamespace(efficiency_num=1, efficiency_den=2)
        for each, end in ((1, 0), (0, 6)):
            all_prefix = []
            for left, right in product(*groups):
                net = [min(d, cap) if d >= 0 else 2*d for d in
                       [*(p - 4 for p in left), *(p - 3 for p in right)]]
                all_prefix.append(tuple(accumulate([*(x-each for x in net), -end], initial=0)))
            brute = Envelope(
                -min(min(x) for x in all_prefix),
                capacity + min(x[-1] - max(x) for x in all_prefix),
                min(x[-1] for x in all_prefix),
                max(max(a-b for i, a in enumerate(x) for b in x[i:]) for x in all_prefix),
                2,
            )
            result = envelope(blocks, 1, cap, capacity, each, end, 1, 2)
            self.assertEqual(result, brute)
            rebuilt = independent_day([(t, masses, ()) for t,masses in blocks], 1, each, end, cap, capacity, grid)
            self.assertEqual(rebuilt, (result[:3], False, result.drawdown > capacity))

    def test_negative_day_gain_uses_finite_opening_but_cannot_repeat(self):
        days = {name: Envelope(4, 6, -4, 4, 0) for name in ("one", "two", "three")}
        cards = {name: v for name,v in days.items() if name != "three"}
        finite, reserve = assess(cards, [["one", "two"]], "chronological", 6, 10)
        self.assertTrue(finite["feasible"])
        self.assertEqual(reserve["one"], (8, 4))
        self.assertFalse(assess(days, [["one", "two", "three"]], "chronological", 6, 10)[0]["feasible"])
        self.assertFalse(assess(cards, [], "any_order", 6, 10)[0]["feasible"])

    def test_equal_standby_energy_may_have_different_headroom(self):
        # An early debit creates room for the later charge.
        blocks = [(0, ((0, 1),)), (0, ((8, 1),))]
        distributed = envelope(blocks, 0, 10, 8, 2, 0, 1, 1)
        end = envelope(blocks, 0, 10, 8, 0, 4, 1, 1)
        self.assertEqual(distributed.gain, end.gain)
        self.assertEqual((distributed.prefix, distributed.headroom), (2, 8))
        self.assertEqual((end.prefix, end.headroom), (0, 4))

    def test_milliwatt_conversion_matches_wh_and_lattice(self):
        grid = SimpleNamespace(power_units_per_W=300_000_000, efficiency_den=100)
        each, final = expense(1000, "distributed", 8640, grid)
        self.assertEqual(expense(1000, "end_of_day", 8640, grid), (0, each * 8640))
        self.assertEqual(final, 0)
        self.assertEqual(lattice_minimum(20, lambda r: r >= 3), 3)
        self.assertIsNone(lattice_minimum(20, lambda r: False))

    def test_capacity_spill_and_auxiliary_debit_are_separate(self):
        blocks = [SimpleNamespace(total=10, count=1, low=10, high=10, target=0)]
        grid = SimpleNamespace(efficiency_num=1, efficiency_den=1, energy_units_per_Wh=1)
        end, card = measured_day(blocks, [10], 4, 8, 10, grid, 2, 1)
        self.assertEqual(end, 7)
        self.assertEqual((card["capacity_spill_Wh"], card["standby_Wh"]), (Q(4), Q(3)))
