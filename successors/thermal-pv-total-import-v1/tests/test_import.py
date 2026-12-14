from itertools import product
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from audit_total_import import step_at_capacity
from dispatch_import import BUY, SAVE, plan_slots


def exhaustive(slots, stock, closing, capacity):
    prices = {stock: 0}
    for f, u, d, direct in slots:
        next_states = {}
        for s, value in prices.items():
            for free in (range(f+1) if f >= 0 else (f,)):
                for buy, sell in product(range(u+1), range(d+1)):
                    t = s + free + buy - sell
                    if 0 <= t <= capacity:
                        price = value + direct + BUY*buy - SAVE*sell
                        next_states[t] = min(price, next_states.get(t, price))
        prices = next_states
    return min((v for s,v in prices.items() if s >= closing), default=None)


class TotalImportTest(unittest.TestCase):
    def test_discharge_uses_surplus_energy_before_it_spills(self):
        slots = [(0, 0, 2, 200), (2, 0, 0, 0)]
        reserve, total, direct, paid, local, optional, required, closing = plan_slots(slots, 2, 2, 2)
        self.assertEqual((reserve, total, direct, paid, local, optional, required, closing),
                         (0, 38, 38, 0, 2, 2, 0, 2))

    def test_future_mandatory_discharge_is_preserved(self):
        slots = [(0, 2, 2, 200), (-2, 0, 0, 200)]
        self.assertEqual(plan_slots(slots, 0, 0, 2)[:4], (0, 600, 400, 2))
        self.assertEqual(plan_slots(slots, 2, 0, 2)[:4], (0, 400, 400, 0))

    def test_both_recursions_match_exhaustive_dispatch(self):
        kinds = ((0,0,1,100), (1,1,0,0), (-1,0,1,200), (0,2,2,200), (2,0,0,0))
        for slots in product(kinds, repeat=3):
            for opening, closing in product(range(4), repeat=2):
                want = exhaustive(slots, opening, closing, 3)
                if want is None:
                    with self.assertRaises(ValueError):
                        plan_slots(slots, opening, closing, 3)
                    continue
                r = a = b = closing
                top = 0
                for f,u,d,direct in reversed(slots):
                    r,a,b,top = step_at_capacity(r,a,b,top,f,u,d,direct,3)
                got = top + 19*max(0,a-opening) + 81*max(0,b-opening)
                self.assertEqual((plan_slots(slots, opening, closing, 3)[1], got), (want, want))
