from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from continuous import evidence, original_root, threshold_certificate
from lattice import hull, price, threshold
from sensitivity_inputs import HERE, delayed, input_data, posterior, sensitivity


class ThresholdTests(unittest.TestCase):
    def test_parent_loads_with_its_own_input_module(self):
        lead = delayed.lead_module()
        self.assertEqual(Path(lead.common.inputs.__file__).resolve().parent,
                         lead.common.bindings.PARENT)

    def test_admission_pins_real_predecessor_and_root_lower_bound(self):
        common = delayed.lead_module().common
        source = input_data(common.load(HERE/'protocol.json'))
        evaluate,knots = original_root(source)
        for (h,arm,alpha),value in source['previous'].items():
            if h==0 and arm==delayed.ARMS[0] and alpha<1:
                self.assertEqual(evaluate(alpha),value)
        self.assertIn(Q(0),knots)

    def test_affine_envelope_prunes_dominated_lines_and_preserves_crossing(self):
        lines = [(Q(0),Q(1)),(Q(0),Q(2)),(Q(-1),Q(3,2)),(Q(3),Q(10))]
        curve = hull(lines)
        self.assertEqual(curve,((0,Q(1,2),0,1),(Q(1,2),1,-1,Q(3,2))))
        for x in range(21):
            a = Q(x,20)
            self.assertEqual(price(curve,a),min(m*a+b for m,b in lines))
        self.assertEqual(threshold(curve,Q(1),Q(1,2))['infimum_positive_sensitivity'],Q(1,2))

    def test_perfect_endpoint_can_be_informative_alone(self):
        curve = hull([(Q(0),Q(1))])
        t = threshold(curve,Q(1),Q(1,2))
        self.assertEqual(t['status'],'PERFECT_ONLY')
        self.assertEqual(threshold_certificate({Q(0):Q(1),Q(1):Q(1)},Q(1),Q(1,2),t,curve,[{}]),t)
        for a in (Q(0),Q(1,3),Q(1,2),Q(1)):
            self.assertEqual(sensitivity(posterior(a)),a)

    def test_affine_contacts_and_immediate_dominance(self):
        seg = (Q(0),Q(1),Q(-1),Q(2))
        def lower(a):
            return 1-a
        self.assertEqual(evidence(seg,Q(0),{Q(1,2):Q(3,2)},lower,set())[0],'PENDING')
        samples = {Q(0):Q(2),Q(1,2):Q(3,2),Q(1):Q(1)}
        self.assertEqual(evidence(seg,Q(0),samples,lower,set())[0],'THREE_AFFINE_CONTACTS')
        self.assertEqual(evidence(seg,Q(1),{Q(1,2):Q(1,2)},lower,set())[0],'IMMEDIATE_CURVE_LOWER_BOUND')
        self.assertEqual(evidence(seg,Q(0),{Q(1,2):Q(2)},lower,set())[0],'EXACT_PROBE_DIFFERS')
