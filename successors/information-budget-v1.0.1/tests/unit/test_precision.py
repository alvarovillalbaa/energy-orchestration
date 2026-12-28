from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
import run
import independent


class PrecisionCorrectionTests(unittest.TestCase):
    def test_first_refusal_now_fits_inside_the_original_interval(self):
        auditor = run.audit_module()
        study = run.record.load(run.ORIGINAL/'results/study.json')
        row = next(r for r in study['roles'] if r['prior_role']=='1/10')['entropy_budgets'][3]
        self.assertEqual(row['tag'],'1/10')
        law = [tuple(map(Q,point)) for point in row['law']]
        a,b = map(Q,row['information_nats'])
        lo,hi = auditor.entropy_bounds(Q(1,10),law)
        self.assertTrue(a<=lo<=hi<=b)

    def test_log_ln_two_contains_known_digits(self):
        a,b = independent.log(Q(2))
        x = Q('0.69314718055994530941723212145817656807550013436025525412068000949339362')
        self.assertTrue(x<=a<=b<x+Q(1,10**71))

    def test_signed_exp_and_endpoint(self):
        a,b = independent.exp(Q(-31,7))
        c,d = independent.exp(Q(31,7))
        self.assertTrue(c*a<=1<=d*b)
        self.assertEqual(independent.exp(Q(0)),(1,1))


if __name__ == '__main__':
    unittest.main()
