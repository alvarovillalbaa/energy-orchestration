from collections import namedtuple
from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from battery_audit import witness
from policy import replay_pair, step
from run import backwards_path, encoded

Day = namedtuple('Day','label net peak')


class PeakFloorTests(unittest.TestCase):
    def test_hourly_caps_and_losses(self):
        self.assertEqual(step(Q(-2),Q(0),Q(0),Q(0),Q(2),Q(1),Q(9,10)),
                         (Q(9,10),Q(0),Q(1),Q(0)))
        self.assertEqual(step(Q(3),Q(1),Q(2),Q(2),Q(2),Q(1),Q(9,10)),
                         (Q(0),Q(21,10),Q(0),Q(9,10)))

    def test_energy_saved_after_peak_is_available_next_day(self):
        days = [Day('first',tuple(map(Q,[-1,-1,3,Q(3,2)])),Q(3)), Day('second',(Q(2),),Q(2))]
        shared = (days,'self_consumption',Q(2),Q(1),Q(1),Q(4,5),Q(1))
        pair = replay_pair(*shared,encoded,backwards_path)
        self.assertEqual(pair['original']['hits'],1)
        self.assertEqual(pair['peak_floor']['hits'],2)
        self.assertEqual(pair['peak_floor']['daily'],[[2,1,True],[1,0,True]])
        independently_computed,_ = witness('self_consumption',True,days,*shared[2:])
        self.assertEqual(pair['peak_floor'],independently_computed)
