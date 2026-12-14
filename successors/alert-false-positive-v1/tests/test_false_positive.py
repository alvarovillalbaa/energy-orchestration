from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from false_positive_audit import enforce_envelope
from false_positive_source import HERE, admitted, delayed, hull, price, roots
from posterior_lattice import planes, query_lattice


class FalsePositiveTests(unittest.TestCase):
    def fixture(self,cold):
        return {'hour':0,'inventory_grid_kwh':[Q(1)],'prefix':[[Q(0)]],
                'cold':[[Q(cold)]],'warm':[[Q(0)]],
                'posterior':[[hull([(Q(3),Q(0)),(Q(0),Q(2))])]]}

    def test_strict_gain_threshold_in_both_report_supports(self):
        layer = self.fixture(2)
        _,_,terms,_ = planes(layer,Q(3,2))
        edge = hull(terms)
        self.assertEqual(price(edge,Q(1,4)),Q(1,2))
        self.assertEqual(query_lattice(layer,Q(1,2),Q(1,4))['import_kwh'],Q(3,2))
        self.assertEqual(query_lattice(layer,Q(3,4),Q(1,4))['import_kwh'],Q(11,8))
        self.assertEqual(query_lattice(layer,Q(1),Q(1))['import_kwh'],Q(3,2))

    def test_certainty_change_keeps_actual_endpoint_separate(self):
        layer = self.fixture(1)
        _,warm,_,perfect = planes(layer,Q(3,2))
        self.assertEqual(query_lattice(layer,Q(1),Q(0))['import_kwh'],perfect)
        self.assertEqual(price(hull(warm),Q(0))-perfect,Q(1,2))

    def test_envelope_validation_checks_all_affine_offers(self):
        candidates = [(Q(3),Q(0)),(Q(0),Q(2))]
        self.assertEqual(enforce_envelope(hull(candidates),candidates),8)
        with self.assertRaisesRegex(ValueError,'dominates every'):
            enforce_envelope([(0,1,Q(3),Q(0))],candidates)

    def test_reopen_both_certified_one_sided_domains(self):
        common = delayed.lead_module().common
        settings = common.load(HERE/'protocol.json')
        report,curves,data = admitted(settings)
        self.assertEqual(len(curves),25)
        self.assertTrue(all(r['support_jumps_kwh']=={'lattice':0,'continuous':0} for r in report['hours']))
        self.assertIsNone(report['hours'][-1]['continuous_threshold']['infimum_positive_sensitivity'])
        self.assertEqual(set(roots(data)),set(delayed.ARMS))
