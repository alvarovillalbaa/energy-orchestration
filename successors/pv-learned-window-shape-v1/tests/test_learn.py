from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from learn import centered, features, fit, limit_shape, requests, solve
from run import SCALE, advance, selection


class ShapeStudyTest(unittest.TestCase):
    def test_centered_units_and_exact_multioutput_solve(self):
        sample = tuple(range(30))
        self.assertEqual(sum(centered(sample)), 0)
        self.assertEqual(sum(features(sample)[:6]), 0)
        self.assertEqual(solve([[2, 1], [1, 2]], [[1, 0], [0, 1]]),
                         [[Q(2, 3), Q(-1, 3)], [Q(-1, 3), Q(2, 3)]])

    def test_bounded_quantization_preserves_exact_request(self):
        for base in range(11):
            output = limit_shape(base, 10, (-19, 0, 1, 3, 9, 8), Q(1, 2))
            self.assertEqual(sum(output), 6 * base)
            self.assertGreaterEqual(min(output), 0)
            self.assertLessEqual(max(output), 10)

    def test_fitted_clock_and_recent_shape_receive_only_issue_fields(self):
        past = tuple(v for v in (100, 110, 120, 130, 140, 150) for _ in range(5))
        model = fit([(8, past, past), (9, past, past[::-1])], 10, 1000)
        names = ('flat', 'clock', 'history_half', 'combined_quiet_half')
        levels = requests(names, past, 8, 200, SCALE, 1000, 20, model)
        self.assertEqual(levels['combined_quiet_half'], levels['flat'])
        self.assertGreater(levels['clock'][-1], levels['clock'][0])
        self.assertTrue(all(5 * sum(v) == sum(past) * SCALE for v in levels.values()))

    def test_selected_dispatch_attains_separate_stock_witness(self):
        scale = 100
        source = [(tuple(x * scale for x in (1, 7, 2, 6)),
                   tuple(x * scale for x in (5, 3, 5, 3)))]
        original = advance(source, 3 * scale, 10 * scale, 4 * scale, False)
        self.assertEqual(original, advance(source, 3 * scale, 10 * scale, 4 * scale, True))
        self.assertEqual(selection(['flat', 'clock'], {'x': {'clock': 7, 'flat': 7}}), {'x': 'flat'})


if __name__ == '__main__':
    unittest.main()
