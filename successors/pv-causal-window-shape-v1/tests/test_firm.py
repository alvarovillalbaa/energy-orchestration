from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from firm import SCALE, WH, dispatch, relaxed, shape
from tape import Segment, Window


class EqualWindowTest(unittest.TestCase):
    def test_uniform_blended_and_clipped_ramps_preserve_wh(self):
        h = (0,) * 15 + (100,) * 15
        for arm in ('flat', 'replay_1_4', 'replay_1_2', 'replay_1', 'ramp_1_4', 'ramp_1_2', 'ramp_1'):
            request = shape(h, arm, 100)
            self.assertEqual(sum(request), sum(h) * SCALE)
            self.assertLessEqual(max(request), 100 * SCALE)
            self.assertGreaterEqual(min(request), 0)
        self.assertEqual(shape(h, 'replay_1', 100), tuple(v * SCALE for v in h))
        ramp = shape(h, 'ramp_1', 100)
        self.assertEqual((ramp[0], ramp[-1]), (0, 100 * SCALE))

    def test_origin_schedule_does_not_use_delivery_samples(self):
        history = (5,) * 10 + (40,) * 20
        before, after = Window(history, (0,) * 30), Window(history, (100,) * 30)
        for arm in ('flat', 'replay_1_4', 'ramp_1'):
            left, _, _ = dispatch([before], arm, 0, 0, 100, 0, None)
            right, _, _ = dispatch([after], arm, 0, 0, 100, 0, None)
            self.assertEqual(left['request_Wh'], right['request_Wh'])
            self.assertEqual(left['schedule_total_variation_W'], right['schedule_total_variation_W'])
            self.assertEqual(left['served_Wh'], 0)
            self.assertEqual(right['served_Wh'], left['request_Wh'])

    def test_coarse_bound_exposes_within_window_timing_loss(self):
        h = (100,) * 15 + (0,) * 15
        w = Window(h, h[::-1])
        cap = 500 * SCALE
        score, _, _ = dispatch([w], 'replay_1', cap, 100 * SCALE, 100, 0, None)
        result = relaxed([Segment(None, None, False, (w,))], cap, 100 * SCALE)
        self.assertEqual(score['served_Wh'], 0)
        self.assertEqual(result[0][0], Q(1500 * SCALE, WH))

    def test_exact_ac_ledgers_with_capacity_and_conversion(self):
        w = Window((50,) * 30, (100,) * 15 + (0,) * 15)
        score, stock, _ = dispatch([w], 'flat', 300 * SCALE, 100 * SCALE, 100, 0, None)
        base = Q(SCALE, WH)
        self.assertEqual(score['served_Wh'], 1050 * base)
        self.assertEqual(score['conversion_loss_Wh'], 300 * base * Q(19, 81))
        self.assertEqual(stock, 0)


if __name__ == '__main__':
    unittest.main()
