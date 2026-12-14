from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
import audit
import record
import study


class AccuracyTests(unittest.TestCase):
    terms = [(Q(1,4),Q(1))]
    lines = [(Q(0),Q(0)),(Q(1,4),Q(-1))]

    def test_positive_value_at_majority_accuracy(self):
        for p, gain in [(Q(1,10),Q(1,20)),(Q(1,4),Q(1,8)),(Q(3,4),Q(0))]:
            self.assertEqual(study.gains(self.terms,p,min(p,1-p)),(0,gain))

    def test_gain_endpoints_match_direct_costs(self):
        points = [(Q(1,3),Q(1,10)),(Q(1,2),Q(1,2)),(Q(4,5),Q(1,9)),(Q(0),Q(0)),(Q(1),Q(0))]
        for p,e in points:
            direct = audit.inspect(self.lines,p,e)
            low,high = study.gains(self.terms,p,e)
            self.assertEqual((low,high),(direct['min_gain_kwh'],direct['max_gain_kwh']))
            self.assertEqual(high,audit.finite_upper(self.lines,p,e))
            rows = study.mass_report(p,e,e/2)
            value = audit.risk(self.lines,(1-p,p))-sum(audit.risk(self.lines,m) for m in rows)
            self.assertLessEqual(low,value)
            self.assertLessEqual(value,high)

    def test_refuses_infeasible_error(self):
        for p,e in [(Q(1,3),Q(2,5)),(Q(1),Q(1,100)),(Q(-1,5),Q(0)),(Q(1,4),Q(-1,10))]:
            with self.subTest(p=p,e=e), self.assertRaisesRegex(ValueError,'Bayes error'):
                study.gains(self.terms,p,e)

    def test_global_and_normalized_peak(self):
        diagonal,normalized,p,u = study.peak_certificate(self.terms)
        self.assertEqual((p,u),(Q(1,4),Q(1,3)))
        self.assertEqual(len(diagonal),3)
        self.assertEqual(len(normalized),3)

    def test_closed_zero_edge(self):
        for p in (Q(1,10),Q(1,4),Q(1,2),Q(3,4)):
            error = study.zero_edge(self.terms,p)
            self.assertGreater(error,0)
            self.assertEqual(study.gains(self.terms,p,error)[0],0)
            self.assertGreater(study.gains(self.terms,p,error/2)[0],0)

    def test_rational_arrangement_boundaries(self):
        vertices = audit.vertices([(0,1,0),(-1,1,0),(1,1,-1),(5,0,-1)])
        self.assertIn((Q(1,5),Q(1,5)),vertices)
        self.assertIn((Q(1,2),Q(1,2)),vertices)
        self.assertTrue(all(isinstance(v,Q) for row in vertices for v in row))

    def test_finite_alphabet_strict_gap_with_bends_on_both_halves(self):
        lines = [(Q(-1),Q(2)),(Q(-1,2),Q(0)),(Q(1),Q(-2))]
        p,e = Q(1,2),Q(1,4)
        endpoints = audit.inspect(lines,p,e)
        self.assertEqual(endpoints['min_gain_kwh'],Q(1,8))
        self.assertEqual(endpoints['max_gain_kwh'],Q(1,8))
        self.assertEqual(audit.finite_upper(lines,p,e),Q(1,4))

    def test_pinned_source_admission_and_reconstruction(self):
        half,closure = record.sources()
        curves,imports = record.reconstruct_source_curves(closure)
        self.assertEqual(len(closure['posterior_cover']),59)
        self.assertEqual(len(half['closed_frontier']),13)
        audit.match(half['basis_imports_kwh'],imports,'bound midpoint and endpoint costs')
        for arm in record.ARMS:
            audit.match(half['posterior_pieces'][arm],curves[arm],'independently admitted source')
