from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import frontier
import record
import study


def fixture(points=(Q(0), Q(1, 2), Q(1))):
    policies = [{'policy_id': j, 'arm': arm, 'branch_cost_kwh': [Q(a), Q(b)]}
        for j, (arm, a, b) in enumerate((arm, a, b) for arm in record.ARMS for a, b in [(10, 0), (4, 4), (0, 10)])]
    oracles = [{'cold_weight': p, 'values': {arm: min(record.line(q, p) for q in policies if q['arm'] == arm) for arm in record.ARMS}} for p in points]
    return oracles, policies


class InformationTests(unittest.TestCase):
    def test_joint_mass_one(self):
        for rho in [Q(1, 2), Q(3, 4), Q(999, 1000), Q(1)]:
            self.assertEqual(sum(r['joint_mass'] for r in frontier.channel(rho)), 1)

    def test_signal_marginals(self):
        for signal in [0, 1]:
            self.assertEqual(sum(r['joint_mass'] for r in frontier.channel(Q(9, 10)) if r['signal'] == signal), Q(1, 2))

    def test_bayes_posteriors(self):
        rows = frontier.channel(Q(3, 4))
        for s in [0, 1]:
            p = sum(r['joint_mass'] for r in rows if r['signal'] == s and r['branch'] == 0) * 2
            self.assertEqual(p, next(r['posterior_cold'] for r in rows if r['signal'] == s))

    def test_imperfect_support_positive(self):
        self.assertTrue(all(r['joint_mass'] > 0 for r in frontier.channel(Q(999, 1000))))

    def test_perfect_zero_mass_roles(self):
        self.assertEqual(sum(r['joint_mass'] == 0 for r in frontier.channel(Q(1))), 2)

    def test_reliability_low_refused(self):
        with self.assertRaises(ValueError):
            frontier.channel(Q(49, 100))

    def test_reliability_high_refused(self):
        with self.assertRaises(ValueError):
            frontier.channel(Q(101, 100))

    def test_affine_policy(self):
        self.assertEqual(record.line({'branch_cost_kwh': [2, 6]}, Q(3, 4)), 3)

    def test_cover_complete(self):
        o, p = fixture()
        rows = frontier.cover(o, p, record.ARMS[0])
        self.assertEqual((rows[0]['left'], rows[-1]['right']), (0, 1))
        self.assertTrue(all(a['right'] == b['left'] for a, b in zip(rows, rows[1:])))

    def test_chord_gap_not_hidden(self):
        o, p = fixture()
        self.assertGreater(max(r['maximum_gap_kwh'] for r in frontier.cover(o, p, record.ARMS[0])), 0)

    def test_adaptive_tie_smaller_weight(self):
        o, p = fixture()
        rows = [r for arm in record.ARMS for r in frontier.cover(o, p, arm)]
        self.assertEqual(frontier.next_weight(rows), Q(2, 5))

    def test_exact_kink_cover(self):
        o, p = fixture((Q(0), Q(2, 5), Q(1, 2), Q(3, 5), Q(1)))
        self.assertTrue(all(r['maximum_gap_kwh'] == 0 for r in frontier.cover(o, p, record.ARMS[0])))

    def test_exact_cover_stops(self):
        o, p = fixture((Q(0), Q(2, 5), Q(1, 2), Q(3, 5), Q(1)))
        self.assertIsNone(frontier.next_weight(frontier.cover(o, p, record.ARMS[0])))

    def test_lower_upper_contain_known_value(self):
        o, p = fixture()
        rows = frontier.cover(o, p, record.ARMS[0])
        for x in [Q(i, 20) for i in range(21)]:
            lo, hi = frontier.at(rows, record.ARMS[0], x)
            v = min(record.line(q, x) for q in p if q['arm'] == record.ARMS[0])
            self.assertLessEqual(lo, v)
            self.assertGreaterEqual(hi, v)

    def test_symmetric_signal_value(self):
        o, p = fixture((Q(0), Q(2, 5), Q(1, 2), Q(3, 5), Q(1)))
        rows = frontier.cover(o, p, record.ARMS[0])
        self.assertEqual(frontier.at(rows, record.ARMS[0], Q(1, 4)), frontier.at(rows, record.ARMS[0], Q(3, 4)))

    def test_noisy_information_monotonicity(self):
        o, p = fixture((Q(0), Q(2, 5), Q(1, 2), Q(3, 5), Q(1)))
        rows = frontier.cover(o, p, record.ARMS[0])
        values = [sum(frontier.at(rows, record.ARMS[0], x)[0] for x in [rho, 1-rho]) / 2 for rho in [Q(1,2),Q(3,4),Q(9,10),Q(1)]]
        self.assertEqual(values, sorted(values, reverse=True))

    def test_support_jump_kept(self):
        policies = [{'policy_id': i, 'arm': arm, 'branch_cost_kwh': [Q(6), Q(6)]} for i, arm in enumerate(record.ARMS)]
        oracles = [{'cold_weight': x, 'values': {arm: Q(6) for arm in record.ARMS}} for x in [Q(0), Q(1,2), Q(1)]]
        rows = [r for arm in record.ARMS for r in frontier.cover(oracles, policies, arm)]
        summary = frontier.summaries(rows, ['999/1000','1'], {arm:[Q(5),Q(5)] for arm in record.ARMS})
        self.assertEqual(summary[0]['expected_import_kwh_interval'], [6,6])
        self.assertEqual(summary[4]['expected_import_kwh_interval'], [5,5])

    def test_infeasible_support_not_warm_claim(self):
        o, p = fixture()
        rows = [r for arm in record.ARMS for r in frontier.cover(o,p,arm)]
        summary = frontier.summaries(rows,['1/2'],{arm:[Q(0),Q(0)] for arm in record.ARMS})
        self.assertTrue(all(r['status']=='INFEASIBLE_POSITIVE_SUPPORT' and r['expected_import_kwh_interval'] is None for r in summary if r['grid_limit_kw']==2))

    def test_zero_weight_keeps_domain_intersection(self):
        class Value:
            @staticmethod
            def envelope(c): return tuple(c)
        a = ([((Q(0),Q(1),Q(0),Q(3)),)], [(Q(1),None)])
        b = ([((Q(1),Q(2),Q(0),Q(5)),)], [(Q(2),Q(3))])
        fs, gs = study.weighted(a,b,Q(0),Value)
        self.assertEqual(fs[0],((Q(1),Q(1),Q(0),Q(5)),))
        self.assertEqual(gs[0],(Q(2),None))

    def test_one_weight_keeps_other_domain(self):
        class Value:
            @staticmethod
            def envelope(c): return tuple(c)
        a = ([((Q(0),Q(1),Q(0),Q(3)),)], [(Q(1),None)])
        b = ([((Q(1),Q(2),Q(0),Q(5)),)], [(Q(2),Q(3))])
        fs, gs = study.weighted(a,b,Q(1),Value)
        self.assertEqual(fs[0],((Q(1),Q(1),Q(0),Q(3)),))
        self.assertEqual(gs[0],(Q(1),None))

    def test_rational_records(self):
        value={'weight':Q(999,1000),'unavailable':None}
        decoded=record.common.records.unpack(__import__('json').loads(record.encoded(value)))
        self.assertEqual(value,decoded)

    def test_archive_pool_roundtrip(self):
        result={'layers':[[((Q(1),Q(1),Q(0),Q(0)),)]], 'lattice':[[tuple(Q(0) if i==4 else None for i in range(9))]], 'proof':[], 'processed_hours':[]}
        data={'cold_weight':Q(1,3),'result':result}
        pool=record.common.storage.encode(data)
        self.assertEqual(record.common.storage.decode(pool),data)

    def test_missing_endpoint_refused(self):
        o,p=fixture((Q(1,2),Q(1)))
        with self.assertRaises(AssertionError): frontier.cover(o,p,record.ARMS[0])

    def test_duplicate_point_refused(self):
        o,p=fixture((Q(0),Q(1,2),Q(1,2),Q(1)))
        with self.assertRaises(AssertionError): frontier.cover(o,p,record.ARMS[0])


if __name__=='__main__': unittest.main()
