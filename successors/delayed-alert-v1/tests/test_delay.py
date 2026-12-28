"""Controls for empty report support, Bayes masses, and forward inventories."""

from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))

from propagate import continuous, forward, lattice, weight
from source import lead_module


class DelayedAlertControls(unittest.TestCase):
    def test_alert_mass_and_no_warning_case(self):
        q = Q(1,3)
        w = weight(q)
        self.assertEqual(w,Q(1,4))
        self.assertEqual(w+(1-w)*q,Q(1,2))
        self.assertEqual(weight(Q(1,2)),0)

    def test_zero_mass_does_not_intersect_infeasible_support(self):
        fixed = [((Q(1),Q(1),Q(0),Q(0)),)]
        empty = [()]
        self.assertEqual(continuous(fixed,[(Q(1),fixed),(Q(0),empty)]),(0,0,1))
        self.assertIsNone(continuous(fixed,[(Q(1,2),fixed),(Q(1,2),empty)]))

    def test_forward_import_direction_and_stock_target(self):
        common = lead_module().common
        engine = common.bindings.module('value')
        block = [[{'edge': {'source_state':0,'target_state':2}, 'frames':[(0,0,0,4)]}]]
        layers,_ = forward(block,engine)
        functions,finite = layers[1]
        target = Q(5,4)
        expected = Q(1,4)/engine.ETA
        self.assertEqual(engine.at(functions[2],target),expected)
        self.assertEqual(finite[2][5],expected)
        self.assertEqual(engine.at(functions[2],Q(3,4)),0)
        self.assertEqual(functions[0],())
        self.assertIsNone(lattice(finite,[(Q(1),[(None,)*9]*7)],engine.GRID))


if __name__=='__main__':
    unittest.main()
