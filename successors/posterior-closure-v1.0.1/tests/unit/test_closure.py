"""T1/T2 authored concave envelopes,full-support endpoints and resource bounds."""
from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
import archive
import audit
import kernel
import record


class Values:
    @staticmethod
    def envelope(candidates):
        return tuple(candidates)


class ClosureControls(unittest.TestCase):
    data_tier = 'T2 invented affine policy vectors and rational continuation domains;no source solves'

    def setUp(self):
        self.frontier = record.frontier()
        self.secondary = record.source_audit()
        self.arm = record.ARMS[0]
        self.settings = {'maximum_additional_oracles': 16, 'single_compressed_pool_cap': 2, 'new_compressed_pool_cap': 16}

    def policies(self, complete=True):
        vectors = [(Q(4), Q(2)), (Q(2), Q(4))]+([(Q(5, 2), Q(5, 2))] if complete else [])
        return [{'policy_id': i, 'arm': self.arm, 'branch_cost_kwh': list(pair)} for i, pair in enumerate(vectors)]

    def oracles(self, points, complete=True):
        policies = self.policies(complete)
        result = []
        for i, p in enumerate(points):
            policy = min(policies, key=lambda row: (record.line(row, p), row['policy_id']))
            result.append({'oracle_id': i, 'cold_weight': p, 'values': {self.arm: record.line(policy, p)},
                'policy_ids': {self.arm: policy['policy_id']}})
        return result

    def test_concavity_lower_chord(self):
        rows = self.frontier.cover(self.oracles([Q(0), Q(1)], False), self.policies(False), self.arm)
        self.assertEqual(max(r['maximum_gap_kwh'] for r in rows), 1)

    def test_largest_gap_at_intersection(self):
        rows = self.frontier.cover(self.oracles([Q(0), Q(1)], False), self.policies(False), self.arm)
        self.assertEqual(self.frontier.next_weight(rows), Q(1, 2))

    def test_intermediate_facet_retains_gaps(self):
        rows = self.frontier.cover(self.oracles([Q(0), Q(1, 2), Q(1)]), self.policies(), self.arm)
        self.assertTrue(any(r['maximum_gap_kwh'] > 0 for r in rows))

    def test_complete_facet_samples_close_everywhere(self):
        rows = self.frontier.cover(self.oracles([Q(0), Q(1, 4), Q(1, 2), Q(3, 4), Q(1)]), self.policies(), self.arm)
        self.assertTrue(all(r['maximum_gap_kwh'] == 0 for r in rows))
        self.assertIsNone(self.frontier.next_weight(rows))

    def test_all_probability_points_have_matching_bounds(self):
        rows = self.frontier.cover(self.oracles([Q(0), Q(1, 4), Q(1, 2), Q(3, 4), Q(1)]), self.policies(), self.arm)
        for i in range(98):
            p = Q(i, 97)
            self.assertEqual(self.frontier.at(rows, self.arm, p), (min(record.line(row, p) for row in self.policies()),)*2)

    def test_partition_is_complete(self):
        rows = self.frontier.cover(self.oracles([Q(0), Q(1, 2), Q(1)]), self.policies(), self.arm)
        self.assertEqual((rows[0]['left'], rows[-1]['right']), (0, 1))
        self.assertTrue(all(a['right'] == b['left'] for a, b in zip(rows, rows[1:])))

    def test_secondary_cover_accepts_authored_positive(self):
        o, p = self.oracles([Q(0), Q(1, 4), Q(1, 2), Q(3, 4), Q(1)]), self.policies()
        self.secondary.check_cover(self.frontier.cover(o, p, self.arm), o, p, self.arm)

    def test_missing_cover_cell_refused(self):
        o, p = self.oracles([Q(0), Q(1, 2), Q(1)]), self.policies()
        rows = self.frontier.cover(o, p, self.arm)
        with self.assertRaises(AssertionError):
            self.secondary.check_cover(rows[1:], o, p, self.arm)

    def test_false_exact_gap_refused(self):
        o, p = self.oracles([Q(0), Q(1, 2), Q(1)]), self.policies()
        rows = self.frontier.cover(o, p, self.arm)
        rows[0]['maximum_gap_kwh'] = Q(0)
        with self.assertRaises(AssertionError):
            self.secondary.check_cover(rows, o, p, self.arm)

    def test_false_lower_slope_refused(self):
        o, p = self.oracles([Q(0), Q(1, 2), Q(1)]), self.policies()
        rows = self.frontier.cover(o, p, self.arm)
        rows[0]['lower_slope'] = Q(99)
        with self.assertRaises(AssertionError):
            self.secondary.check_cover(rows, o, p, self.arm)

    def test_duplicate_oracle_refused(self):
        with self.assertRaises(AssertionError):
            self.frontier.cover(self.oracles([Q(0), Q(0), Q(1)]), self.policies(), self.arm)

    def test_missing_endpoint_refused(self):
        with self.assertRaises(AssertionError):
            self.frontier.cover(self.oracles([Q(0), Q(1, 2)]), self.policies(), self.arm)

    def test_resource_exact_closure_has_priority(self):
        self.assertEqual(kernel.stop(None, 16, 16, self.settings), 'EXACT_COMPLETE_POSTERIOR')

    def test_query_cap_retains_unresolved(self):
        self.assertEqual(kernel.stop(Q(1, 3), 16, 0, self.settings), 'ADDITIONAL_QUERY_CAP')

    def test_byte_reserve_stops_before_proof(self):
        self.assertEqual(kernel.stop(Q(1, 3), 0, 15, self.settings), 'NEW_POOL_BYTE_RESERVE')

    def test_exact_reserve_fits(self):
        self.assertIsNone(kernel.stop(Q(1, 3), 0, 14, self.settings))

    def test_independent_stopping_matches(self):
        for candidate in [None, Q(1, 3)]:
            for queries in [0, 15, 16]:
                for used in [0, 14, 15, 16]:
                    self.assertEqual(kernel.stop(candidate, queries, used, self.settings), audit.stopping(candidate, queries, used, self.settings))

    def test_archive_reserve(self):
        self.assertTrue(archive.may_start(14, self.settings))
        self.assertFalse(archive.may_start(15, self.settings))

    def test_negative_watermark_refused(self):
        with self.assertRaises(ValueError):
            archive.may_start(-1, self.settings)

    def test_path_escape_refused(self):
        for name in ['../weight-00.json.xz', '/weight-00.json.xz', 'weight-../a.json.xz', 'weight-00.json']:
            with self.assertRaises(ValueError):
                archive.path(name)

    def terminal(self):
        return ([[(Q(0), Q(1), Q(2), Q(3))]], [(Q(2), None)]), ([[(Q(1, 2), Q(2), Q(4), Q(5))]], [(Q(7), Q(8))])

    def test_zero_weight_still_intersects_continuous_support(self):
        cold, warm = self.terminal()
        functions, grids = kernel.weighted(cold, warm, Q(0), Values)
        self.assertEqual(functions[0], ((Q(1, 2), Q(1), Q(4), Q(5)),))

    def test_zero_weight_still_retains_lattice_absence(self):
        cold, warm = self.terminal()
        self.assertEqual(kernel.weighted(cold, warm, Q(0), Values)[1], [(Q(7), None)])

    def test_weight_one_still_retains_other_absence(self):
        cold, warm = self.terminal()
        warm[1][0] = (None, Q(8))
        self.assertEqual(kernel.weighted(cold, warm, Q(1), Values)[1], [(None, None)])

    def test_weighted_coefficients(self):
        cold, warm = self.terminal()
        functions, grids = kernel.weighted(cold, warm, Q(1, 4), Values)
        self.assertEqual(functions[0][0][2:], (Q(7, 2), Q(9, 2)))
        self.assertEqual(grids[0][0], Q(23, 4))

    def test_isolated_common_atom_preserved(self):
        cold = ([[(Q(0), Q(1), Q(0), Q(1))]], [(Q(1),)])
        warm = ([[(Q(1), Q(2), Q(0), Q(2))]], [(Q(2),)])
        self.assertEqual(kernel.weighted(cold, warm, Q(1, 2), Values)[0][0][0][:2], (1, 1))

    def test_disjoint_support_not_restored_by_zero_weight(self):
        cold = ([[(Q(0), Q(1), Q(0), Q(1))]], [(None,)])
        warm = ([[(Q(2), Q(3), Q(0), Q(2))]], [(Q(2),)])
        functions, grids = kernel.weighted(cold, warm, Q(0), Values)
        self.assertEqual(functions, [()])
        self.assertEqual(grids, [(None,)])

    def test_invalid_weight_refused(self):
        cold, warm = self.terminal()
        for weight in [Q(-1), Q(2)]:
            with self.assertRaises(ValueError):
                kernel.weighted(cold, warm, weight, Values)

    def test_channel_masses_preserve_prior(self):
        for rho in [Q(1, 2), Q(3, 4), Q(1)]:
            rows = self.frontier.channel(rho)
            self.assertEqual(sum(r['joint_mass'] for r in rows), 1)
            self.assertEqual(sum(r['joint_mass'] for r in rows if r['branch'] == 0), Q(1, 2))

    def test_perfect_channel_zero_wrong_labels(self):
        self.assertTrue(all(r['joint_mass'] == 0 for r in self.frontier.channel(Q(1)) if r['branch'] != r['signal']))

    def test_invalid_signal_reliability_refused(self):
        for rho in [Q(0), Q(2)]:
            with self.assertRaises(ValueError):
                self.frontier.channel(rho)


    def test_complete_parent_freeze_literal(self):
        self.assertEqual(len(record.SOURCE_FREEZE), 64)
        self.assertEqual(record.sha(record.NOISY/'freeze.json'), record.SOURCE_FREEZE)

    def test_actual_parent_admission_before_matrix(self):
        settings = record.original.checked(record.SOURCE_FREEZE)
        self.assertEqual(settings['version'], 'en03/noisy-signal/1.0.0')


if __name__ == '__main__':
    unittest.main()
