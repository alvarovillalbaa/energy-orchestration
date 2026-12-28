import copy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from fractions import Fraction
from types import SimpleNamespace
from unittest.mock import patch

import reachability as model
import study


class StudyTests(unittest.TestCase):
    def test_first_evidence_write_is_exclusive(self):
        with TemporaryDirectory(prefix='en03-continuous-test-') as temporary:
            path = Path(temporary) / 'result.json'
            study.write_new(path, {'original': True})
            with self.assertRaises(FileExistsError):
                study.write_new(path, {'replacement': True})
            self.assertEqual(json.loads(path.read_bytes()), {'original': True})

    def test_envelope_rejects_source_parent_units_and_evidence_mutations(self):
        with TemporaryDirectory(prefix='en03-continuous-test-') as temporary:
            path = Path(temporary) / 'result.json'
            study.write_new(path, {'unit_fixture': True})
            value = {'run_id': 'a' * 64, 'source_sha256': 'b' * 64, 'admission_id': 'c' * 64, 'prior_study_run_id': 'd' * 64}
            artifact = study.envelope(path, value)
            study.validate_envelope(artifact, path, value)
            for keys, wrong in [(('project_id',), 'EN-04'), (('evidence_class',), 'measured'),
                                (('units', 'power'), 'W'), (('provenance', 'producer_revision'), 'd' * 64),
                                (('provenance', 'parent_artifact_ids'), [])]:
                bad = copy.deepcopy(artifact)
                target = bad
                for key in keys[:-1]:
                    target = target[key]
                target[keys[-1]] = wrong
                with self.assertRaises(ValueError):
                    study.validate_envelope(bad, path, value)

    def test_public_evaluation_denies_wrong_registered_bytes_before_analysis(self):
        with self.assertRaisesRegex(ValueError, 'registered input bytes'):
            model.evaluate(b'{}', {}, model.SEAL_SHA, '2026-01-01T00:00:00Z', b'{}', {})

    def test_public_error_preserves_original_cause_and_partial_witness(self):
        from energy_orchestration.model import Frame
        protocol = json.loads((model.HERE / 'protocol.json').read_bytes())
        cases = [{'scenario_id': name, 'hours': [{'price_eur_kwh': .12, 'edges': []}]} for name in protocol['scenarios']]
        finite = {'run_id': 'manufactured-prior', 'conditions': [{'scenario_id': name, 'grid_limit_kw': grid, 'shared_feasibility': False}
                                for name in protocol['scenarios'] for grid in protocol['grid_limits_kw']]}
        raw, prior = b'{"manufactured_admission":true}', model.canonical(finite)
        fake = SimpleNamespace(Frame=Frame, strict_json=json.loads, input_contract=lambda: None,
                               load_input=lambda *a: {'cases': cases, 'admission_id': 'fixture'})
        partial = {'status': 'witness_error', 'processed_backward_hours': [0],
                   'failure': {'type': 'ArithmeticError', 'reason': 'original reconstruction failure'},
                   'layers': [{s: () for s in range(7)} for _ in range(2)],
                   'witness': {'thermal_states': [0, 0], 'edge_ids': ['fixture'],
                               'battery_energy_kwh': [Fraction(1)] * 3,
                               'quarters': [{'slot': i, 'frame': {}, 'action': {}} for i in range(2)]}}
        with patch.object(model, 'ADMISSION_SHA', model.sha(raw)), patch.object(model, 'FINITE_STUDY_SHA', model.sha(prior)), \
                patch.object(model, 'predecessor', return_value=fake), patch.object(model, 'solve', return_value=partial):
            value = model.evaluate(raw, {}, model.SEAL_SHA, '2026-01-01T00:00:00Z', prior, protocol)
        self.assertEqual(value['error_conditions'], 6)
        for row in value['rows']:
            self.assertEqual(row['status'], 'witness_error')
            self.assertEqual(row['failure']['reason'], 'original reconstruction failure')
            self.assertEqual(len(row['witness']['quarters']), 2)
            self.assertNotIn('thermal_replay', row)


if __name__ == '__main__':
    unittest.main()
