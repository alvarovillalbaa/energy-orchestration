from datetime import datetime, timedelta, timezone
from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from independent import verify_path
from meters import pair
from run import sizing
sys.path.pop(0)


class PeakShaving(unittest.TestCase):
    def test_late_surplus_cannot_pay_earlier_peak(self):
        net = [Q(3), Q(-4)]
        out = sizing(net,Q(2),Q(3),Q(1),['2'])
        self.assertEqual(out['status'], 'chronology_obstruction')
        self.assertEqual(out['required_initial_kWh_at_empty_terminal'], 1)
        self.assertIsNone(verify_path(net,out,Q(2),Q(3),Q(1)))

    def test_exact_losses_and_power_limit(self):
        net = list(map(Q,(-3,3,3)))
        lossy = sizing(net,Q(2),Q(3),Q(9,10),['2','5'])
        self.assertEqual(lossy['minimum_capacity_kWh'], Q(20,9))
        self.assertEqual(lossy['capacity_cards_kWh'], ['5'])
        self.assertEqual(verify_path(net,lossy,Q(2),Q(3),Q(9,10)), Q(20,9))
        blocked = sizing(net,Q(2),Q(1,2),Q(1),['5'])
        self.assertEqual(blocked['status'], 'power_obstruction')

    def test_counter_differences_do_not_fill_or_reset_meter(self):
        t = datetime(2016,1,1,tzinfo=timezone.utc)
        names = ['fake_grid_import','fake_grid_export']
        prev = t-timedelta(hours=1)
        source = {prev: (dict(zip(names,(Q(10),Q(22)))),set()),
                  t: (dict(zip(names,(Q(11),Q(24)))),set())}
        self.assertEqual(pair(source,t,names), ('usable',(1,2)))
        source[prev][1].add(names[0])
        self.assertEqual(pair(source,t,names), ('flagged_interpolation',None))
        source[prev][1].clear()
        source[t][0][names[0]] = Q(0)
        self.assertEqual(pair(source,t,names), ('decreasing_counter',None))
