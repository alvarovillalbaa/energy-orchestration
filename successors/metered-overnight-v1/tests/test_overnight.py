from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from dispatch import day_map, optimum, rules
from overnight_audit import check_witness, lower_stock_optimum, verify_rule
from source import Day
sys.path.pop(0)


def day(label, rates, original=None):
    values = tuple(map(Q,rates))
    return Day(label, values, max(Q(0),*values), original)


class Overnight(unittest.TestCase):
    def test_capacity_saturation_and_consumption_domain(self):
        stock = day_map((Q(0),Q(2),Q(0)), (Q(1),Q(0),Q(1)), Q(3), Q(2))
        self.assertEqual(stock, (Q(1),Q(0),Q(2)))
        self.assertIsNone(day_map((Q(0),Q(2)), (Q(3),Q(0)), Q(3), Q(2)))

    def test_maximum_count_can_trade_away_a_daily_empty_success(self):
        days = [day('a',(-2,5),Q(1)), day('b',(0,2)), day('c',(0,2))]
        c,p,eta,factor = Q(1),Q(1),Q(1),Q(4,5)
        ordinary = optimum(days,c,p,eta,factor)
        protected = optimum(days,c,p,eta,factor,preserve=True)
        self.assertEqual(ordinary['chosen_days'], [False,True,True])
        self.assertEqual(protected['chosen_days'], [True,False,False])
        for result,guard in ((ordinary,set()),(protected,{'a'})):
            check_witness(days,result,c,p,eta,factor,guard)
            self.assertEqual(lower_stock_optimum(days,c,p,eta,factor,guard)[0],result['hits'])

    def test_rule_prefix_isolation_and_terminal_trimming(self):
        history = [day('a',(-2,0)), day('b',(0,2))]
        args = (Q(2),Q(2),Q(9,10),Q(4,5),Q(1),False)
        replay = rules(history,*args)
        alternate = rules([history[0],day('b',(10,0))],*args)
        self.assertEqual(replay['daily'][0],alternate['daily'][0])
        self.assertGreater(replay['daily'][0][1],0)
        self.assertEqual(replay['daily'][1][0],Q(19,50))
        verify_rule(history,replay,*args)
