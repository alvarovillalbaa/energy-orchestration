from fractions import Fraction as Q
import math
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
import audit
import directed
import independent
import propose
import record
import study


class InformationTests(unittest.TestCase):
    def setUp(self):
        self.model = [(Q(0),Q(1)),(Q(1),Q(0))]
        self.offsets = {'toy':(Q(0),Q(0))}

    def test_symmetric_binary_contacts(self):
        lo,hi,slope,_ = propose.candidate(self.model,0.5,1.)
        self.assertAlmostEqual(lo,1/(1+math.e))
        self.assertAlmostEqual(hi,1-lo)
        self.assertEqual(slope,0)

    def test_directed_elementary_near_boundaries(self):
        for operation,fn,inputs in [('ln',independent.log,[Q(1),Q(1,10**15),Q(99,100)]),
                                     ('exp',independent.exp,[Q(0),Q(-47,5),Q(15,7)])]:
            for x in inputs:
                a,b = directed.bounds(directed.enclosure(operation,x))
                c,d = fn(x)
                self.assertTrue(a<=c<=d<=b)

    def test_endpoint_caps(self):
        for tag,expected in [('0',Q(0)),('1',Q(1,2))]:
            row = study.section(Q(1,2),tag,'budget',None,self.model,self.offsets)
            self.assertEqual(row['objective_optimum_interval_kwh'],[expected,expected])
            audit.check(row,tag,'budget',Q(1,2),self.model,self.offsets,Q(0))

    def test_strict_price_inaction_excludes_kink(self):
        self.assertTrue(directed.no_report_strict(Q(1,10),Q(1),self.model))
        self.assertTrue(independent.no_report_strict(Q(1,10),Q(1),self.model))
        self.assertFalse(directed.no_report_strict(Q(1,2),Q(100),self.model))

    def test_capacity_primal_dual_with_affine_offset(self):
        p,tag = Q(1,2),'1/4'
        extra = {'toy':(Q(3),Q(7))}
        row = study.section(p,tag,'budget',propose.capacity(self.model,p,Q(tag)),self.model,extra)
        audit.check(row,tag,'budget',p,self.model,extra,Q(1,10**10))
        latent = list(row['law'])
        latent[0] = (latent[0][0],Q(0))
        with self.assertRaisesRegex(ValueError,'exact Bayes plausibility'):
            audit.check({**row,'law':latent},tag,'budget',p,self.model,extra,Q(1,10**10))

    def test_source_reconstruction_and_single_real_role(self):
        prior,model,offsets = record.sources()
        self.assertEqual((prior,model,offsets),record.sources(independent=True))
        self.assertEqual(len(model),7)
        p,tag = Q(1,2),'1/10'
        proposal = propose.capacity([tuple(map(float,r)) for r in model],p,Q(tag))
        row = study.section(p,tag,'budget',proposal,model,offsets)
        audit.check(row,tag,'budget',p,model,offsets,Q(1,10**10))


if __name__ == '__main__':
    unittest.main()
