"""Actual full-report refusals and explicit byte/certificate exchange checks."""
import argparse
import copy
from datetime import datetime, timezone
from fractions import Fraction as Q
from pathlib import Path
import sys
import analyze_noisy_signal as presentation
record, OWNER, STAGE, OUT = presentation.record, presentation.OWNER, presentation.STAGE, presentation.OUT
FREEZE = presentation.FREEZE


def negative(check=False):
    path = OUT / 'noisy-signal-negative.json'
    study_sha, audit_sha = presentation.pins()
    if check:
        result = record.load(path)
        assert result['status'] == 'PASS' and result['checker_sha256'] == record.sha(Path(__file__)) and result['study_sha256'] == study_sha
        assert result['audit_sha256'] == audit_sha and len(result['checks']) == 8 and all(c['rejected'] for c in result['checks'])
        assert path.read_bytes() == record.encoded(result)
        print({'status': 'PASS', 'negative_readbacks': 8, 'corruptions_reexecuted': False})
        return
    import audit
    original = record.load(STAGE / 'results/study.json')
    audit.verify(original, FREEZE, study_sha)
    changes = [('missing-posterior-oracle', lambda d: d['oracles'].pop()),
        ('wrong-signal-mass', lambda d: d['channel_roles'][0].update(joint_mass=Q(1))),
        ('false-perfect-endpoint', lambda d: d['support_endpoint'][0].update(perfect_signal_import_kwh=Q(0))),
        ('infeasible-support-promoted', lambda d: d['summary'][2].update(status='EXACT_NOISY_SIGNAL_VALUE', expected_import_kwh_interval=[Q(0), Q(0)])),
        ('global-closure-flag-reversed', lambda d: d.update(all_posterior_weights_globally_resolved=not original['all_posterior_weights_globally_resolved'])),
        ('future-prefix-stock-changed', lambda d: d['policies'][0]['branch_paths'][1]['battery_energy_kwh'].__setitem__(0, Q(0))),
        ('feasible-affine-cost-rewritten', lambda d: d['policies'][0]['branch_cost_kwh'].__setitem__(0, Q(0))),
        ('physical-validation-promoted', lambda d: d.update(physical_validation=True))]
    checks = []
    for label, mutation in changes:
        fake = copy.deepcopy(original)
        mutation(fake)
        assert fake != original
        try:
            audit.verify(fake, FREEZE, study_sha)
        except ValueError as e:
            checks.append({'case': label, 'rejected': True, 'structured_errors': [{'code': 'certified_full_report_mismatch', 'message': str(e)}]})
        else:
            raise ValueError('altered complete report admitted:' + label)
    record.write(path, {'status': 'PASS', 'checker_sha256': record.sha(Path(__file__)), 'study_sha256': study_sha,
        'audit_sha256': audit_sha, 'checks': checks, 'complete_report_corruptions_refused': len(checks),
        'positive_baseline_independently_recomputed': True, 'certified_baseline_cached_within_process': True,
        'source_or_first_outcomes_mutated': False})
    print({'status': 'PASS', 'full_report_refusals': len(checks)})


def catalogue_errors(obj):
    errors = []
    for e in obj['complete_prefix_payloads']:
        name = e['payload_path']
        path = OWNER / name
        if Path(name).is_absolute() or '..' in Path(name).parts or path.is_symlink() or not path.resolve().is_relative_to(OWNER):
            errors.append({'code': 'noisy_prefix_path', 'path': name})
            continue
        if record.sha(path) != e['compressed_sha256'] or path.stat().st_size != e['compressed_bytes']:
            errors.append({'code': 'noisy_prefix_compressed_digest', 'path': name})
            continue
        raw, pool, data = record.common.storage.read(path)
        import hashlib
        if hashlib.sha256(pool).hexdigest() != e['pool_sha256'] or len(pool) != e['pool_bytes']:
            errors.append({'code': 'noisy_prefix_pool_digest', 'path': name})
    return errors


def contracts(check=False):
    sys.path.insert(0, str(OWNER.parent / 'research-contracts/src'))
    from research_contracts import validate, verify_payloads
    p = record.checked(FREEZE)
    study_sha, audit_sha = presentation.pins()
    path = OUT / 'noisy-signal-fnd.json'
    created = record.load(path)['created_at'] if check else datetime.now(timezone.utc).isoformat()
    prefix = str(STAGE.relative_to(OWNER)) + '/'
    parent = record.load(OWNER / 'docs/results/2026/11-18/shared-prefix-study.artifact.json')['artifact_id']
    entries = [('freeze', prefix + 'freeze.json'), ('source-binding', 'successors/noisy-signal-v1/source-binding.json'),
        ('protocol', prefix + 'protocol.json'), ('study', prefix + 'results/study.json'), ('audit', prefix + 'results/audit.json'),
        ('analysis', 'docs/results/2026/11-20/noisy-signal-analysis.json'), ('posterior-cover', 'docs/results/2026/11-20/noisy-signal-cover.csv'),
        ('certificate-catalogue', 'docs/results/2026/11-20/noisy-signal-certificate-catalogue.json')]
    def errors(obj):
        found = validate(obj, 'artifact', root=OWNER) + verify_payloads(obj, root=OWNER)
        if obj['units'] != p['units']:
            found.append({'code': 'noisy_signal_unit_profile', 'path': 'units'})
        return found
    artifacts, checks = [], []
    for label, payload in entries:
        obj = {'schema_version': '0.1.0', 'artifact_id': 'EN-03:noisy-signal:1.0.1:' + label, 'project_id': 'EN-03',
            'artifact_type': 'ConditionalImperfectSignalEvidence', 'producer_version': 'sha256:' + FREEZE,
            'payload_schema': 'en03/noisy-signal/' + label + '/1.0.1', 'payload_path': payload, 'payload_sha256': record.sha(OWNER / payload),
            'units': dict(p['units']), 'evidence_class': 'derived', 'provenance': {'created_at': created, 'producer_revision': 'sha256:' + FREEZE,
                'source_refs': ['successors/noisy-signal-v1/reference.md', prefix + 'deviation.md', 'successors/shared-prefix-dispatch-v1/reference.md'],
                'parent_artifact_ids': [parent]}, 'limitations': p['limits']}
        assert not errors(obj), errors(obj)
        target = OUT / ('noisy-signal-' + label + '.artifact.json')
        if check:
            assert target.read_bytes() == record.encoded(obj)
        else:
            record.write(target, obj)
        artifacts.append({'path': target.name, 'sha256': record.sha(target)})
        for kind in ['payload-hash', 'producer', 'units']:
            fake = copy.deepcopy(obj)
            if kind == 'payload-hash': fake['payload_sha256'] = '0' * 64
            elif kind == 'producer': fake['producer_version'] = 'main'
            else: fake['units']['energy'] = 'kW'
            found = errors(fake)
            assert found
            checks.append({'artifact': label, 'tamper': kind, 'rejected': True, 'structured_errors': found})
    catalogue = record.load(OUT / 'noisy-signal-certificate-catalogue.json')
    assert not catalogue_errors(catalogue)
    graph = []
    for kind in ['compressed', 'pool', 'path']:
        fake = copy.deepcopy(catalogue)
        if kind == 'compressed': fake['complete_prefix_payloads'][0]['compressed_sha256'] = '0' * 64
        elif kind == 'pool': fake['complete_prefix_payloads'][0]['pool_sha256'] = '0' * 64
        else: fake['complete_prefix_payloads'][0]['payload_path'] = '../outside.json.xz'
        found = catalogue_errors(fake)
        assert found
        graph.append({'case': kind, 'rejected': True, 'structured_errors': found})
    result = {'status': 'PASS', 'created_at': created, 'artifacts': artifacts, 'checks': checks,
        'generic_refusals': len(checks), 'certificate_graph_refusals': graph,
        'bound_complete_prefixes': len(catalogue['complete_prefix_payloads']), 'new_dataset_issued': False,
        'scope': 'Schema,bytes,producer,units and complete referenced pool integrity;global mathematics is supplied by the separate independent audit.',
        'FND_source_changed': False, 'physical_validation': False}
    if check:
        assert path.read_bytes() == record.encoded(result)
    else:
        record.write(path, result)
    print({'status': 'PASS', 'artifacts': len(artifacts), 'generic_refusals': len(checks), 'graph_refusals': len(graph)})


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('mode', choices=['negative', 'contracts'])
    p.add_argument('--check', action='store_true')
    a = p.parse_args()
    globals()[a.mode](a.check)
