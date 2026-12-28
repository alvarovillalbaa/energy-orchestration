from collections import namedtuple
from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from local_audit import independent_replay
from run import encoded
from telemetry import available, clip, replay

Day = namedtuple('Day','label net peak')


class LatencyTests(unittest.TestCase):
    def test_delay_releases_neither_current_nor_more_recent_controlled_flow(self):
        old = available(tuple(map(Q,[1,5,9])),[Q(1),Q(4)],2,2,Q(4,5),'last_report_command',0)
        changed = available(tuple(map(Q,[1,50,900])),[Q(1),Q(60)],2,2,Q(4,5),'last_report_command',0)
        self.assertEqual(old,changed)
        self.assertEqual(old,(Q(1),Q(1),0))

    def test_yesterday_forecast_keeps_previous_reading_and_resets_the_peak(self):
        net = tuple(map(Q,[-3]+[6]*23+[90]))
        self.assertEqual(available(net,[Q(5)]*24,24,1,Q(4,5),'previous_day_command',24),
                         (Q(0),Q(-3),23))

    def test_guard_saturates_magnitude_without_reversing_direction(self):
        self.assertEqual(clip(Q(1),Q(0),Q(2)),(0,0))
        self.assertEqual(clip(Q(0),Q(1),Q(-2)),(0,0))
        self.assertEqual(clip(Q(0),Q(1),Q(2,5)),(0,Q(2,5)))

    def test_finite_replay_uses_matching_guard_and_interval_accounting(self):
        days = [Day('one',tuple(map(Q,[-1,-1,2,2]+[0]*20)),Q(2))]
        case = {'delay_hours':1,'dispatch':'last_report_command'}
        args = Q(2),Q(1),Q(9,10),Q(4,5)
        result = replay(days,case,*args,encoded,lambda *_:None)
        self.assertEqual(result,independent_replay(days,1,'last_report_command',*args))
        self.assertEqual(result['metrics']['wrong_direction_hours'],1)
