"""Independent carried-path readback,whole-record refusals and FND envelopes."""
import argparse
import ast
import copy
from datetime import datetime, timezone
from fractions import Fraction as Q
from pathlib import Path
import sys

OWNER = Path(__file__).resolve().parents[1]
STAGE = OWNER/'successors/posterior-closure-v1.0.1'
OUT = OWNER/'docs/results/2026/11-21'
sys.path.insert(0, str(STAGE))
sys.path.insert(0, str(OWNER.parent/'research-contracts/src'))
import record
import archive
import audit
from analyze_posterior_closure import PINS


def paths(check=False):
    settings = record.checked(PINS['freeze.json'])
    old = record.accepted()
    report = record.load(STAGE/'results/study.json')
    v = record.parent_module('verification')
    v.independent_process()
    lead = record.lead()
    by, tails, cases, admission, prefixes = lead.sources(settings)
    checker = record.common.module('_posterior_path_readback', OWNER/'docs/results/2026/11-17/check_continuous_battery_feasibility_v1.py')
    tally = {'exact_bus_quarters_checked': 0, 'thermal_hours_checked': 0, 'thermal_scalar_comparisons': 0, 'maximum_thermal_discrepancy': 0.}
    for policy in old['policies']+report['additional_policies']:
        both = []
        for bi, branch in enumerate(record.BRANCHES):
            full = lead.expand(policy['branch_paths'][bi], cases[4, branch])
            thermal = record.common.inputs.inherited().predecessor().replay_thermal_path(cases[4, branch]['case'], full)
            assert thermal['valid'] and full['imported_energy_kwh'] == policy['branch_cost_kwh'][bi]
            checker.witness(record.common.adapt(full, thermal), cases[4, branch]['case'], cases[4, branch]['base_frames'], tally)
            if policy['arm'] == 'quarter_kwh_lattice':
                assert all((energy*4).denominator == 1 for energy in full['battery_energy_kwh'])
            state, energy = full['thermal_states'][24], full['battery_energy_kwh'][96]
            assert sum((q['action']['imported_kw']/4 for q in full['quarters'][96:]), Q(0)) == record.common.scalar(tails[4, branch], policy['arm'], 24, state, energy)
            both.append(full)
        record.common.same_prefix(*both)
        assert record.common.observations(cases[4, record.BRANCHES[0]])[:24] == record.common.observations(cases[4, record.BRANCHES[1]])[:24]
    tally.pop('maximum_thermal_discrepancy')
    original = OWNER/'successors/posterior-closure-v1/record.py'
    literals = [node.args[0].value for node in ast.walk(ast.parse(original.read_text())) if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute) and node.func.attr == 'checked' and node.args and isinstance(node.args[0], ast.Constant)]
    assert len(literals) == 1 and len(literals[0]) == 52 and len(record.SOURCE_FREEZE) == 64
    assert record.sha(record.NOISY/'freeze.json') == record.SOURCE_FREEZE
    result = {'status': 'PASS', 'policies_rechecked': len(old['policies'])+len(report['additional_policies']),
        'old_policies_rechecked': len(old['policies']), 'new_policies_rechecked': len(report['additional_policies']),
        'branch_paths_rechecked': 2*(len(old['policies'])+len(report['additional_policies'])), 'checks': tally,
        'literal_readback': {'rejected': literals[0], 'accepted': record.SOURCE_FREEZE, 'missing_characters': 12},
        'reused_not_new_observations': True, 'physical_validation': False}
    path = OUT/'posterior-closure-source-paths.json'
    if check:
        assert path.read_bytes() == record.encoded(result)
    else:
        record.write(path, result)
    print(record.encoded(result).decode(), end='')


def negative(check=False):
    original = record.load(STAGE/'results/study.json')
    proof = audit.verify(original, PINS['freeze.json'], PINS['results/study.json'])
    assert record.encoded(proof) == (STAGE/'results/audit.json').read_bytes()
    changes = [
        ('missing-cover-cell', lambda d: d['posterior_cover'].pop()),
        ('lower-chord-promotion', lambda d: d['posterior_cover'][0].update(lower_intercept=Q(0))),
        ('upper-policy-loss', lambda d: d['posterior_cover'][0].update(upper_policy_id=-1)),
        ('gap-promotion', lambda d: d['posterior_cover'][0].update(maximum_gap_kwh=Q(1))),
        ('oracle-loss', lambda d: d['additional_oracles'].pop()),
        ('duplicate-new-weight', lambda d: d['additional_oracles'][1].update(cold_weight=d['additional_oracles'][0]['cold_weight'])),
        ('oracle-value-zero', lambda d: d['additional_oracles'][0]['values'].update({record.ARMS[0]: Q(0)})),
        ('resource-watermark-zero', lambda d: d['discovery_steps'][-1].update(new_compressed_bytes_before_call=0)),
        ('false-stop-reason', lambda d: d.update(stop_reason='ADDITIONAL_QUERY_CAP')),
        ('false-global-unresolved', lambda d: d.update(all_posterior_weights_globally_resolved=False)),
        ('new-policy-invented', lambda d: d['counts'].update(additional_policy_vectors=1)),
        ('old-proof-count-lost', lambda d: d.update(source_oracle_count=0)),
        ('source-pool-hash', lambda d: d['source_pool_readbacks'][0].update(pool_sha256='0'*64)),
        ('summary-loss', lambda d: d['summary'].pop()),
        ('channel-support-change', lambda d: d['channel_roles'][0].update(joint_mass=Q(0))),
        ('marginal-loss', lambda d: d['source_branch_oracle_roles'].pop()),
        ('negative-support-erased', lambda d: d.update(two_kW_positive_support='FEASIBLE')),
        ('empirical-forecast-promotion', lambda d: d.update(empirical_forecast_skill_established=True)),
        ('physical-promotion', lambda d: d.update(physical_validation=True)),
        ('native-promotion', lambda d: d.update(native_admission=True)),
        ('extra-operating-claim', lambda d: d.update(controller_ready=True))]
    checks = []
    for name, mutate in changes:
        fake = copy.deepcopy(original)
        mutate(fake)
        try:
            audit.verify(fake, PINS['freeze.json'], PINS['results/study.json'])
        except ValueError as exc:
            checks.append({'case': name, 'rejected': True, 'structured_errors': [{'code': 'posterior_closure_complete_record_refusal', 'message': str(exc)}]})
        else:
            raise AssertionError('accepted corrupt report:'+name)
    path_checks = []
    receipt = original['additional_oracles'][0]['certificate']
    for name, filename, binding in [('path', '../weight-00.json.xz', receipt),
        ('compressed-hash', receipt['file'], dict(receipt, compressed_sha256='0'*64)),
        ('pool-hash', receipt['file'], dict(receipt, pool_sha256='0'*64))]:
        try:
            archive.read(filename, binding)
        except ValueError as exc:
            path_checks.append({'case': name, 'rejected': True, 'structured_errors': [{'code': 'posterior_pool_path_or_identity', 'message': str(exc)}]})
        else:
            raise AssertionError('accepted forged pool:'+name)
    result = {'status': 'PASS', 'positive_complete_audit_recomputed': True, 'whole_record_refusals': len(checks),
        'checks': checks, 'pool_refusals': path_checks, 'cached_complete_audit_reused_for_corruptions': True,
        'checker_sha256': record.sha(Path(__file__)), 'study_sha256': PINS['results/study.json']}
    path = OUT/'posterior-closure-negative.json'
    if check:
        assert path.read_bytes() == record.encoded(result)
    else:
        record.write(path, result)
    print(record.encoded({'status': 'PASS', 'whole_record_refusals': len(checks), 'pool_refusals': len(path_checks)}).decode(), end='')


def contracts(check=False):
    from research_contracts import validate, verify_payloads
    record.checked(PINS['freeze.json'])
    target = OUT/'posterior-closure-fnd.json'
    created = record.load(target)['created_at'] if check else datetime.now(timezone.utc).isoformat()
    parent = record.load(OWNER/'docs/results/2026/11-20/noisy-signal-study.artifact.json')['artifact_id']
    units = {'energy': 'kWh', 'power': 'kW', 'temperature': 'degC', 'time': 'hour', 'probability': '1'}
    artifacts, checks = [], []

    def errors(obj):
        found = validate(obj, 'artifact', root=OWNER)+verify_payloads(obj, root=OWNER)
        if obj['units'] != units:
            found.append({'code': 'posterior_closure_units', 'path': 'units'})
        return found

    prefix = 'successors/posterior-closure-v1.0.1/'
    payloads = [('freeze', prefix+'freeze.json'), ('source-binding', prefix+'source-binding.json'),
        ('study', prefix+'results/study.json'), ('audit', prefix+'results/audit.json'),
        ('analysis', 'docs/results/2026/11-21/posterior-closure-analysis.json'),
        ('active-pieces', 'docs/results/2026/11-21/posterior-closure-active-pieces.csv'),
        ('reliability', 'docs/results/2026/11-21/posterior-closure-reliability.csv'),
        ('source-paths', 'docs/results/2026/11-21/posterior-closure-source-paths.json')]
    for name, payload in payloads:
        obj = {'schema_version': '0.1.0', 'artifact_id': 'EN-03:posterior-closure:1.0.1:'+name, 'project_id': 'EN-03',
            'artifact_type': 'CompletePosteriorValueEvidence', 'producer_version': 'sha256:'+PINS['freeze.json'],
            'payload_schema': 'en03/posterior-closure/'+name+'/1.0.1', 'payload_path': payload,
            'payload_sha256': record.sha(OWNER/payload), 'units': units, 'evidence_class': 'derived',
            'provenance': {'created_at': created, 'producer_revision': 'sha256:'+PINS['freeze.json'],
                'source_refs': [prefix+'reference.md', prefix+'deviation.md', prefix+'verification-note.md'], 'parent_artifact_ids': [parent]},
            'limitations': ['Conditional on the same exposed two-future synthetic support,authored probabilities,finite thermal graph and exact source battery coefficients.',
                'Two new complete prefix proofs reuse13old global proofs and16old policy vectors in place;not independent empirical confirmation or new plant measurements.',
                'All24signal summaries,24joint masses,8oracle marginals and2kWsupport negatives remain. Literal perfect support and full-support limits stay distinct.',
                'Exact posterior/reliability values do not imply equality of feasible sets,complete optimal-policy enumeration,empirical forecast calibration or physical qualification.',
                'Original truncated-pin admission refusal and development observation failure remain;the accepted source check is fully enforced.',
                'No actuator,native/EN05adaptive whole-site admission,electrical operating authority,publication,fresh installation or recovered-laptop merge.']}
        assert not errors(obj), errors(obj)
        path = OUT/('posterior-closure-'+name+'.artifact.json')
        if check:
            assert path.read_bytes() == record.encoded(obj)
        else:
            record.write(path, obj)
        artifacts.append({'path': path.name, 'sha256': record.sha(path)})
        for kind in ['hash', 'producer', 'units']:
            fake = copy.deepcopy(obj)
            if kind == 'hash':
                fake['payload_sha256'] = '0'*64
            elif kind == 'producer':
                fake['producer_version'] = 'main'
            else:
                fake['units']['energy'] = 'kW'
            found = errors(fake)
            assert found
            checks.append({'artifact': name, 'tamper': kind, 'rejected': True, 'structured_errors': found})
    result = {'status': 'PASS', 'created_at': created, 'artifacts': artifacts, 'checks': checks,
        'structured_tamper_refusals': len(checks), 'new_physical_dataset_claimed': False, 'FND_source_changed': False,
        'native_admission': False}
    if check:
        assert target.read_bytes() == record.encoded(result)
    else:
        record.write(target, result)
    print(record.encoded({'status': 'PASS', 'artifacts': len(artifacts), 'tamper_refusals': len(checks)}).decode(), end='')


if __name__ == '__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('mode', choices=['paths', 'negative', 'contracts'])
    cli.add_argument('--check', action='store_true')
    args = cli.parse_args()
    globals()[args.mode](args.check)
