"""Authored exact controls for distinct support and channel boundaries."""
from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
import audit
import study

PIECES = [(Q(0),Q(1,4),Q(0),Q(1)), (Q(1,4),Q(3,4),Q(1,4),Q(0)), (Q(3,4),Q(1),Q(1),Q(-1))]
LINES = {p[2:] for p in PIECES}


class ForecastTest(unittest.TestCase):
    def test_absent_report_has_zero_cost(self):
        self.assertEqual(audit.risk(LINES,Q(0),Q(0)),0)

    def test_negative_mass_refused(self):
        with self.assertRaisesRegex(ValueError,'nonnegative'):
            audit.risk(LINES,Q(-1,10),Q(0))

    def test_likelihood_triangle_vertices(self):
        for d,b,value in [(0,0,0),(0,1,0),(1,0,Q(1,4))]:
            self.assertEqual(audit.gain(LINES,Q(d),Q(b)),value)

    def test_same_accuracy_different_gain(self):
        points,gaps=study.compare(study.frontier(study.hinges(PIECES)),[Q(1,4)],Q(1,4))
        row=points[0]
        self.assertEqual(row['accuracy'],Q(5,8))
        self.assertEqual(row['minimum_gain'],0)
        self.assertEqual(row['symmetric_gain'],0)
        self.assertEqual(row['maximum_binary_gain'],Q(1,32))
        self.assertEqual(row['maximum_finite_alphabet_gain'],Q(1,16))

    def test_hinge_and_perspective_agree(self):
        for d,b in [(Q(1,3),Q(2,3)), (Q(3,4),Q(1,9)), (Q(2,9),Q(1,3)), (Q(0),Q(1,2))]:
            self.assertEqual(study.gain_at(study.hinges(PIECES),d,b),audit.gain(LINES,d,b))

    def test_center_kink_without_beta_crossing(self):
        pieces=[(Q(0),Q(1,2),Q(0),Q(1)),(Q(1,2),Q(1),Q(1),Q(-1))]
        rows=study.frontier(study.hinges(pieces))
        summary,_=study.compare(rows,[Q(1,5)],Q(1,2))
        self.assertEqual(summary[0]['minimum_gain'],Q(1,10))
        self.assertEqual(summary[0]['maximum_binary_gain'],Q(1,10))
        self.assertGreater(audit.certify_frontier(rows,{p[2:] for p in pieces},Q(1,2)),0)

    def test_affine_difference_for_unequal_prior(self):
        masses=[(Q('1/5'),Q('1/6')), (Q('1/3'),Q('3/10'))]
        offset,slope=Q('7/13'),Q('4/11')
        shifted={(a+offset,b+slope) for a,b in LINES}
        delta=sum(audit.risk(shifted,w,c)-audit.risk(LINES,w,c) for w,c in masses)
        self.assertEqual(delta,offset+slope*Q(7,15))

    def test_reconstructed_envelope_refuses_an_unattained_extreme(self):
        rows=study.frontier(study.hinges(PIECES))
        self.assertGreater(audit.certify_frontier(rows,LINES,Q(1,4)),0)
        rows[0]['maximum_binary_gain']=(Q(1),Q(0))
        with self.assertRaises(ValueError):
            audit.certify_frontier(rows,LINES,Q(1,4))


if __name__=='__main__':
    unittest.main()
