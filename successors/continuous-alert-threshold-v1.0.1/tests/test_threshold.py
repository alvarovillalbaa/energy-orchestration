from fractions import Fraction as Q
from pathlib import Path
from types import SimpleNamespace
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from conditional import probabilities, terminal
from gain_bound import bounds, effective
from threshold_source import HERE, accepted, delayed, first_segments, parents


class ThresholdTests(unittest.TestCase):
    def test_scaled_cost_identity_on_shared_prefix(self):
        a,b = Q(3,10),Q(1,5)
        e = effective(a,b)
        F,Ci,Wi,Cj,Wj = map(Q,(1,5,2,6,1))
        two = F+(a*Ci+b*Wi+(1-a)*Cj+(1-b)*Wj)/2
        constant = F+(Ci+Wi)/2
        certifying = F+(e*Ci+(1-e)*Cj+Wj)/2
        self.assertEqual(two,b*constant+(1-b)*certifying)
        self.assertEqual(e,Q(1,8))
        self.assertEqual(probabilities(a,b),[(Q(1,4),Q(3,5)),(Q(3,4),Q(7,15))])

    def test_exact_first_segment_and_monotone_lower_bound(self):
        tau,right = Q(1,10),Q(1,4)
        data = {'hour':10,'baseline_lattice_kwh':Q(1),'first_segment':(tau,right,Q(1)),
                'threshold_status':'EXACT_ALL_FALSE_POSITIVE_RATES',
                'cold_only_limit_curve':[(0,tau,0,Q(1)),(tau,1,-1,Q(11,10))]}
        root = [(0,Q(1,2),2,0),(Q(1,2),1,-2,2)]
        beta = Q(1,5)
        self.assertEqual(bounds(data,root,Q(7,25),beta),[0,0])
        self.assertEqual(bounds(data,root,Q(3,10),beta),[Q(1,50)]*2)
        self.assertEqual(bounds(data,root,Q(3,5),beta),[Q(3,25),Q(8,25)])
        self.assertEqual(bounds(data,root,Q(1),Q(1)),[0,0])

    def test_open_all_earlier_first_intervals(self):
        common = delayed.lead_module().common
        p = common.load(HERE/'protocol.json')
        settings,study = parents(p)
        previous,_,_ = accepted(settings)
        noted = first_segments(p,previous,study)
        self.assertEqual(len(noted),25)
        self.assertEqual(sum(s is not None for s in noted),24)
        self.assertIsNone(noted[-1])

    def test_terminal_provides_a_sized_candidate_collection(self):
        def envelope(candidates):
            self.assertEqual(len(candidates),1)
            return candidates

        shared = [(Q(0),Q(2),Q(0),Q(4))]
        cold = ([[*shared]],[(Q(4),)])
        warm = ([[ (0,2,0,Q(1)) ]],[(Q(1),)])
        data = {'blocks':[], 'cold':[cold], 'warm':[warm],
                'domain':SimpleNamespace(envelope=envelope)}
        curves,lattice = terminal(data,Q(3,5))
        self.assertEqual(curves,[[(Q(0),Q(2),Q(0),Q(14,5))]])
        self.assertEqual(lattice,[(Q(14,5),)])
