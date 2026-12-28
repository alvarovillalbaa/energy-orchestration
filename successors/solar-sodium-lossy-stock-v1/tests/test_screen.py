import sys
import unittest
from fractions import Fraction as Q
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from run_screen import scale_bounds


class ScaleTests(unittest.TestCase):
    def test_scale_can_bind_at_different_ends(self):
        bands = scale_bounds(Q(10),Q(50),(Q(4),Q(10)),(Q(25),Q(30)))
        self.assertEqual(bands["energy_scale"],[Q(1),Q(5,2)])
        self.assertEqual(bands["joint_scale"],[Q(5,3),Q(5,2)])

    def test_cell_terminal_conversion_preserves_duration_only(self):
        before = scale_bounds(Q(10),Q(50),(Q(4),Q(10)),(Q(25),Q(30)))
        ratio = Q(10,9)
        after = scale_bounds(10*ratio,50*ratio,(Q(4),Q(10)),(Q(25),Q(30)))
        self.assertEqual(after["joint_scale"],[x*ratio for x in before["joint_scale"]])


if __name__=="__main__":
    unittest.main()
