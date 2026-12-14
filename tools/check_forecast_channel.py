"""Verify the forecast likelihood frontier and its portable evidence envelopes."""
import argparse
from copy import deepcopy
from datetime import datetime, timezone
import json
from pathlib import Path
from hashlib import sha256
import sys

OWNER = Path(__file__).resolve().parents[1]
OUT = OWNER/'docs/results/2026/11-24'
STAGE = OWNER/'successors/forecast-channel-v1'
sys.path.insert(0, str(STAGE))
import audit
import record

FREEZE = '21e41da2e308cfedf29c9d0e8a6464542c8b9a88965bf15653e240c48a866720'
STUDY = '92d0c1cd412c3228539af41b64aa18521b03841eac6862ee7aa94e7bc127109e'
AUDIT = '3291c01716e91448f4e2bf936e6e5448c262f56d4f9628817aa0a0d21b7abc41'


def admitted():
    p = record.checked(FREEZE)
    study, verification = STAGE/'results/study.json', STAGE/'results/audit.json'
    assert record.sha(study) == STUDY and record.sha(verification) == AUDIT
    result = record.load(study)
    assert record.encoded(audit.check(result, FREEZE, STUDY, p)) == verification.read_bytes()
    return result, p


def verify_negative(result, protocol):
    checks = []
    mutations = {
        'partial_cover': lambda r: r['closed_frontier'].pop(),
        'false_upper': lambda r: r['closed_frontier'][-1].update(maximum_binary_gain=['0','0']),
        'illegal_witness': lambda r: r['closed_frontier'][0].update(minimum_witness_beta=['-1','0']),
        'false_symmetric': lambda r: r['closed_frontier'][-1].update(symmetric_gain=['0','0']),
        'false_validation': lambda r: r.update(physical_validation=True),
        'false_support': lambda r: r.update(two_kW_positive_cold_prior_status='FEASIBLE'),
        'extra_claim': lambda r: r.update(guarantees_physical_savings=True),
        'alter_spread_peak': lambda r: r['largest_gaps']['binary_spread'].update(gain_gap_kwh='0'),
    }
    for name, mutate in mutations.items():
        modified = deepcopy(result)
        mutate(modified)
        try:
            audit.check(modified, FREEZE, STUDY, protocol)
        except ValueError as exc:
            assert str(exc)
            checks.append({'case': name, 'rejected': True, 'reason': str(exc)})
        else:
            raise AssertionError(name)
    return checks


def contracts(result, protocol, created):
    from research_contracts import validate, verify_payloads

    parent_path = OWNER/'docs/results/2026/11-21/posterior-closure-study.artifact.json'
    source = record.load(parent_path)
    assert source['payload_sha256'] == record.PINS['results/study.json']
    assert validate(source, 'artifact', root=OWNER)+verify_payloads(source, root=OWNER) == []
    sources = ['urn:sha256:'+v for v in record.PINS.values()]
    sources.append('urn:sha256:'+record.sha(STAGE/'source-binding.json'))
    producer = 'sha256:'+FREEZE
    parent_ids = [source['artifact_id']]

    def errors(obj):
        found = validate(obj, 'artifact', root=OWNER)+verify_payloads(obj, root=OWNER)
        for name, value in [('units', protocol['units']), ('producer_version', producer), ('evidence_class', 'derived')]:
            if obj[name] != value:
                found.append({'code': 'forecast_channel_'+name, 'path': name})
        provenance = obj['provenance']
        if provenance['source_refs'] != sources or provenance['parent_artifact_ids'] != parent_ids or provenance['producer_revision'] != producer:
            found.append({'code': 'forecast_channel_source_graph', 'path': 'provenance'})
        return found

    artifacts, checks = {}, []
    for name, location in [('freeze', 'freeze.json'), ('study', 'results/study.json'), ('audit', 'results/audit.json')]:
        payload = STAGE/location
        obj = {'schema_version': '0.1.0', 'artifact_id': f'EN-03:forecast-channel:1.0.0:{name}',
            'project_id': 'EN-03', 'artifact_type': 'ExactForecastChannelValueEvidence', 'producer_version': producer,
            'payload_schema': f'en03/forecast-channel/{name}/1.0.0', 'payload_path': str(payload.relative_to(OWNER)),
            'payload_sha256': record.sha(payload), 'units': protocol['units'], 'evidence_class': 'derived',
            'provenance': {'created_at': created, 'producer_revision': producer, 'source_refs': sources,
                'parent_artifact_ids': parent_ids}, 'limitations': protocol['limits']}
        assert not errors(obj), errors(obj)
        artifacts[f'forecast-channel-{name}.artifact.json'] = obj
        mutations = {'payload_hash': ('payload_sha256', '0'*64), 'producer': ('producer_version', 'main'),
            'units': ('units', {**protocol['units'], 'expected_import': 'J'})}
        if name == 'study':
            mutations['false_empirical'] = ('evidence_class', 'empirical')
            mutations['wrong_parent'] = ('provenance', {**obj['provenance'], 'parent_artifact_ids': []})
            mutations['missing_source'] = ('provenance', {**obj['provenance'], 'source_refs': sources[:-1]})
        for label, (field, value) in mutations.items():
            found = errors({**obj, field: value})
            assert found, (name, label)
            checks.append({'artifact': name, 'case': label, 'rejected': True, 'structured_errors': found})
    return artifacts, {'status': 'PASS', 'created_at': created, 'source_ref_count': len(sources),
        'source_parent_artifact_sha256': record.sha(parent_path), 'source_intervals_checked': result['counts']['source_intervals'],
        'checks': checks, 'physical_validation': False, 'new_measurements': 0}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--check', action='store_true')
    args = cli.parse_args()
    result, protocol = admitted()
    name = 'forecast-channel-portable.json'
    created = record.load(OUT/name)['created_at'] if args.check else datetime.now(timezone.utc).isoformat()
    payloads, receipt = contracts(result, protocol, created)
    receipt['negative_report_checks'] = verify_negative(result, protocol)
    receipt['artifact_sha256'] = {name: sha256(record.encoded(body)).hexdigest() for name, body in payloads.items()}
    payloads[name] = receipt
    if not args.check:
        assert all(not (OUT/n).exists() for n in payloads)
    for name, body in payloads.items():
        if args.check:
            assert (OUT/name).read_bytes() == record.encoded(body), name
        else:
            record.write(OUT/name, body)
    print(json.dumps({'status': 'PASS', 'artifact_envelopes': len(receipt['artifact_sha256']),
        'envelope_refusals': len(receipt['checks']), 'report_refusals': len(receipt['negative_report_checks'])}))


if __name__ == '__main__':
    main()
