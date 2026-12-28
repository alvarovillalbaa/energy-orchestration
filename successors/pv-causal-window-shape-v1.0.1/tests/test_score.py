from datetime import datetime, timedelta
from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from run import score
from firm import relaxed
from tape import Segment, Window


class DailyLedgerTest(unittest.TestCase):
    def test_metric_keys_from_each_date_feed_aggregate(self):
        first = datetime(2023, 6, 20, 23, 55)
        boundary = first + timedelta(minutes=5)
        finish = boundary + timedelta(minutes=5)
        one = Window((60,) * 30, (100,) * 30)
        two = Window((100,) * 30, (10,) * 30)
        rows = [Segment(first, boundary, False, (one,)), Segment(boundary, finish, True, (two,))]
        modes = (0, 0)
        report = score(modes, rows, 'flat', 100, relaxed(rows, *modes))
        total = report['sums']
        self.assertEqual(total['served_Wh'], Q(2100, 360000))
        self.assertEqual(total['request_Wh'], Q(4800, 360000))
        self.assertEqual(total['schedule_maximum_jump_W'], Q(40, 1000))
        self.assertEqual(list(report['days']), ['2023-06-20', '2023-06-21'])
        self.assertEqual(sum(v['served_Wh'] for v in report['days'].values()), total['served_Wh'])


if __name__ == '__main__':
    unittest.main()
