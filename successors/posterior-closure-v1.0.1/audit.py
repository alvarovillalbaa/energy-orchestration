"""Separate polygon/lattice prefix proofs and exact whole-posterior closure."""
import argparse
from fractions import Fraction as Q
from functools import lru_cache
from pathlib import Path
import sys
import archive
import record


def stopping(candidate, queries, used, settings):
    if candidate is None:
        return 'EXACT_COMPLETE_POSTERIOR'
    if queries >= settings['maximum_additional_oracles']:
        return 'ADDITIONAL_QUERY_CAP'
    if used+settings['single_compressed_pool_cap'] > settings['new_compressed_pool_cap']:
        return 'NEW_POOL_BYTE_RESERVE'
    return None


def validate_report(report, settings, pin):
    v = record.parent_module('verification')
    v.independent_process()
    if any(getattr(m, '__file__', None) and Path(m.__file__).resolve() in [record.HERE/'study.py', record.HERE/'kernel.py'] for m in list(sys.modules.values())):
        raise ValueError('new primary imported by independent audit')
    old = record.accepted()
    older_audit = record.source_audit()
    lead = record.lead()
    by, tails, cases, admission, old_prefixes = lead.sources(settings)
    assert admission == old['composition_admission']
    assert (report['version'], report['status'], report['freeze_sha256'], report['parent_pins']) == (record.VERSION, 'PASS', pin, record.PINS)
    assert report['source_oracle_count'] == 13 and report['source_policy_count'] == 16
    reopened = [record.old_payload(o) for o in old['oracles']]
    assert report['source_pool_readbacks'] == reopened
    assert all(record.common.scalar(old_prefixes[4, 'causal'], arm) == old['oracles'][0]['values'][arm] for arm in record.ARMS)
    added, new_policies = report['additional_oracles'], report['additional_policies']
    assert len(added) <= settings['maximum_additional_oracles']
    oracles, policies = old['oracles']+added, old['policies']+new_policies
    assert [p['policy_id'] for p in policies] == list(range(len(policies)))
    assert len({(p['arm'], *p['branch_cost_kwh']) for p in policies}) == len(policies)
    checker = record.common.module('_posterior_full_witness_check', record.OWNER/'docs/results/2026/11-17/check_continuous_battery_feasibility_v1.py')
    tally = {'exact_bus_quarters_checked': 0, 'thermal_hours_checked': 0, 'thermal_scalar_comparisons': 0, 'maximum_thermal_discrepancy': 0.}
    for policy in new_policies:
        assert policy['arm'] in record.ARMS and policy['both_native_thermal_replays_valid'] is True and len(policy['branch_paths']) == 2
        assert set(policy) == {'policy_id', 'arm', 'branch_cost_kwh', 'branch_paths', 'first_discovered_at', 'both_native_thermal_replays_valid'}
        expanded = []
        for bi, branch in enumerate(record.BRANCHES):
            full = lead.expand(policy['branch_paths'][bi], cases[4, branch])
            thermal = record.common.inputs.inherited().predecessor().replay_thermal_path(cases[4, branch]['case'], full)
            assert thermal['valid'] and full['imported_energy_kwh'] == policy['branch_cost_kwh'][bi]
            checker.witness(record.common.adapt(full, thermal), cases[4, branch]['case'], cases[4, branch]['base_frames'], tally)
            if policy['arm'] == 'quarter_kwh_lattice':
                assert all((energy*4).denominator == 1 for energy in full['battery_energy_kwh'])
            thermal_state, energy = full['thermal_states'][24], full['battery_energy_kwh'][96]
            assert sum((q['action']['imported_kw']/4 for q in full['quarters'][96:]), Q(0)) == record.common.scalar(tails[4, branch], policy['arm'], 24, thermal_state, energy)
            expanded.append(full)
        record.common.same_prefix(*expanded)
        assert record.common.observations(cases[4, record.BRANCHES[0]])[:24] == record.common.observations(cases[4, record.BRANCHES[1]])[:24]
        assert policy['first_discovered_at'] == next(o['cold_weight'] for o in added if policy['policy_id'] in o['policy_ids'].values())
    cold, warm = [record.common.tail_card(tails[4, branch]) for branch in record.BRANCHES]
    prefix_checks, terminal_checks, used = [], [], 0
    assert len(report['discovery_steps']) == len(added)+1
    for i in range(len(added)+1):
        current = old['oracles']+added[:i]
        maxima, candidate = older_audit.discovery(current, policies)
        reason = stopping(candidate, i, used, settings)
        assert report['discovery_steps'][i] == {'step': i, 'maximum_gap_kwh': maxima, 'next_cold_weight': candidate,
            'new_compressed_bytes_before_call': used, 'stop_reason': reason}
        if i == len(added):
            assert reason is not None and report['stop_reason'] == reason
            break
        assert reason is None and candidate == added[i]['cold_weight']
        oracle = added[i]
        assert oracle['oracle_id'] == 13+i and 0 <= candidate <= 1 and all(o['cold_weight'] != candidate for o in current)
        assert set(oracle) == {'oracle_id', 'cold_weight', 'certificate', 'values', 'policy_ids', 'reuse'}
        assert oracle['reuse'] == 'new complete prefix proof' and oracle['certificate']['file'] == 'weight-'+str(i).zfill(2)+'.json.xz'
        raw, pool, data = archive.read(oracle['certificate']['file'], oracle['certificate'])
        assert set(data) == {'grid_limit_kw', 'cold_weight', 'result'} and data['grid_limit_kw'] == 4 and data['cold_weight'] == candidate
        result = record.restore(data['result'])
        functions, grids = result['layers'][24], result['lattice'][24]
        count = 0
        for state in range(7):
            candidates = []
            for a, b, m, c in cold[0][state]:
                for x, y, n, d in warm[0][state]:
                    lo, hi = max(a, x), min(b, y)
                    if lo <= hi:
                        candidates.append((lo, hi, candidate*m+(1-candidate)*n, candidate*c+(1-candidate)*d))
            count += v.vertices.verify_envelope(functions[state], candidates)
            assert grids[state] == tuple(None if a is None or b is None else candidate*a+(1-candidate)*b for a, b in zip(cold[1][state], warm[1][state], strict=True))
        terminal_checks.append(count)
        prefix_checks.append(v.verify_prefix(result, by['heating-mild', 4]['blocks'][:24], (functions, grids)))
        for arm in record.ARMS:
            policy = next(p for p in policies if p['policy_id'] == oracle['policy_ids'][arm])
            assert policy['arm'] == arm and record.line(policy, candidate) == record.common.scalar(result, arm) == oracle['values'][arm]
        used += len(raw)
        assert used <= settings['new_compressed_pool_cap']
    assert len({o['cold_weight'] for o in oracles}) == len(oracles)
    for arm in record.ARMS:
        older_audit.check_cover(report['posterior_cover'], oracles, policies, arm)
    for row in report['posterior_cover']:
        assert row['arm'] in record.ARMS
        assert set(row) == {'arm', 'left', 'right', 'lower_slope', 'lower_intercept', 'upper_slope', 'upper_intercept', 'upper_policy_id', 'maximum_gap_kwh', 'status'}
    # All registered summary/support roles were already exact and must stay identical.
    for key in ['summary', 'support_endpoint', 'channel_roles', 'source_branch_oracle_roles', 'two_kW_positive_support']:
        assert report[key] == old[key]
    for row in report['summary']:
        if row['grid_limit_kw'] == 4 and row['reliability'] < 1:
            bounds = [older_audit.point(report['posterior_cover'], row['arm'], x) for x in [row['reliability'], 1-row['reliability']]]
            assert row['expected_import_kwh_interval'] == [sum(v[k] for v in bounds)/2 for k in [0, 1]]
    for arm in record.ARMS:
        assert record.common.scalar(old_prefixes[2, 'heating-cold'], arm) is None
        values = [older_audit.point(report['posterior_cover'], arm, x) for x in [Q(0), Q(1)]]
        assert next(r for r in report['support_endpoint'] if r['arm'] == arm)['near_perfect_limit_kwh_interval'] == [sum(v[k] for v in values)/2 for k in [0, 1]]
    counts = {'posterior_oracle_weights': len(oracles), 'additional_oracle_weights': len(added), 'reused_oracle_weights': 13,
        'feasible_affine_policy_vectors': len(policies), 'additional_policy_vectors': len(new_policies),
        'cover_intervals': len(report['posterior_cover']), 'exact_cover_intervals': sum(c['maximum_gap_kwh'] == 0 for c in report['posterior_cover']),
        'positive_gap_intervals': sum(c['maximum_gap_kwh'] > 0 for c in report['posterior_cover']), 'summary_roles': 24,
        'channel_joint_mass_roles': 24, 'source_branch_oracle_roles': 8, 'new_compressed_scientific_bytes': used,
        'reopened_source_compressed_bytes': sum(r['compressed_bytes'] for r in reopened)}
    assert report['counts'] == counts and report['all_posterior_weights_globally_resolved'] == (candidate is None)
    assert report['new_measurements'] == 0 and report['probabilities_are_authored'] is True and report['physical_validation'] is False
    assert report['empirical_forecast_skill_established'] is False and report['native_admission'] is False and report['operating_authority'] == 'none'
    assert set(report) == {'version', 'status', 'freeze_sha256', 'parent_pins', 'source_oracle_count', 'source_policy_count',
        'additional_oracles', 'additional_policies', 'discovery_steps', 'posterior_cover', 'summary', 'support_endpoint',
        'channel_roles', 'source_branch_oracle_roles', 'source_pool_readbacks', 'stop_reason', 'counts',
        'all_posterior_weights_globally_resolved', 'two_kW_positive_support', 'new_measurements', 'probabilities_are_authored',
        'physical_validation', 'empirical_forecast_skill_established', 'native_admission', 'operating_authority'}
    v.independent_process()
    tally.pop('maximum_thermal_discrepancy')
    return {'version': record.VERSION, 'status': 'PASS', 'freeze_sha256': pin, 'study_sha256': record.sha(record.HERE/'results/study.json'),
        'counts': counts, 'new_global_prefix_checks': prefix_checks, 'weighted_terminal_checks': terminal_checks,
        'new_policy_witness_checks': tally, 'source_prefix_proofs_reused_not_globally_regenerated': 13,
        'whole_posterior_and_discovery_verified': True, 'primary_optimizer_imported': False,
        'formal_proof_checker': False, 'physical_validation': False, 'new_measurements': 0, 'operating_authority': 'none'}


@lru_cache(maxsize=1)
def certified(pin, study_sha):
    assert record.sha(record.HERE/'results/study.json') == study_sha
    obj = record.load(record.HERE/'results/study.json')
    return obj, validate_report(obj, record.checked(pin), pin)


def verify(report, pin, study_sha):
    original, result = certified(pin, study_sha)
    if record.encoded(report) != record.encoded(original):
        raise ValueError('complete report differs from independently certified source record')
    return result


if __name__ == '__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('mode', choices=['capture', 'replay'])
    cli.add_argument('--freeze-sha256', required=True)
    cli.add_argument('--study-sha256', required=True)
    cli.add_argument('--audit-sha256')
    args = cli.parse_args()
    target = record.HERE/'results/audit.json'
    if args.mode == 'capture':
        record.write(record.HERE/'results/first-audit-attempt.json', {'freeze_sha256': args.freeze_sha256, 'preserve_on_failure': True})
    elif record.sha(target) != args.audit_sha256:
        raise ValueError('external audit identity')
    try:
        result = verify(record.load(record.HERE/'results/study.json'), args.freeze_sha256, args.study_sha256)
        if args.mode == 'capture':
            record.write(target, result)
        elif target.read_bytes() != record.encoded(result):
            raise ValueError('exact independent replay differs')
        print({'status': 'PASS', 'counts': result['counts'], 'audit_sha256': record.sha(target)})
    except Exception as exc:
        path = record.HERE/('results/first-failure-audit-'+args.mode+'.json')
        if not path.exists():
            record.write(path, {'status': 'FAIL', 'exception': type(exc).__name__, 'reason': str(exc), 'freeze_sha256': args.freeze_sha256})
        raise
