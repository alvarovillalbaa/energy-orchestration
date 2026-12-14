"""Independent Bellman,full-path and complete-interval posterior audit."""
import argparse
from fractions import Fraction as Q
from functools import lru_cache
from pathlib import Path
import sys
import archive
import record


def point(rows, arm, x):
    selected = [r for r in rows if r['arm'] == arm and r['left'] <= x <= r['right']]
    assert selected
    return [max(r['lower_slope'] * x + r['lower_intercept'] for r in selected),
        min(r['upper_slope'] * x + r['upper_intercept'] for r in selected)]


def check_cover(rows, oracles, policies, arm):
    selected = [r for r in rows if r['arm'] == arm]
    assert selected and selected[0]['left'] == 0 and selected[-1]['right'] == 1
    assert all(a['right'] == b['left'] for a, b in zip(selected, selected[1:]))
    samples = sorted((o['cold_weight'], o['values'][arm]) for o in oracles)
    slopes = [(b[1] - a[1]) / (b[0] - a[0]) for a, b in zip(samples, samples[1:])]
    assert all(a >= b for a, b in zip(slopes, slopes[1:]))
    choices = [p for p in policies if p['arm'] == arm]
    for row in selected:
        left, right = row['left'], row['right']
        assert 0 <= left < right <= 1 and not any(left < p < right for p, v in samples)
        middle = (left + right) / 2
        a, va = max(p for p in samples if p[0] <= middle)
        b, vb = min(p for p in samples if p[0] >= middle)
        slope = (vb - va) / (b - a)
        assert (row['lower_slope'], row['lower_intercept']) == (slope, va - slope * a)
        chosen = next(p for p in choices if p['policy_id'] == row['upper_policy_id'])
        cold, warm = chosen['branch_cost_kwh']
        assert (row['upper_slope'], row['upper_intercept']) == (cold - warm, warm)
        for x in [left, right]:
            actual = row['upper_slope'] * x + row['upper_intercept']
            assert all(actual <= record.line(p, x) for p in choices)
        gaps = [(row['upper_slope'] - row['lower_slope']) * x + row['upper_intercept'] - row['lower_intercept'] for x in [left, right]]
        assert min(gaps) >= 0 and row['maximum_gap_kwh'] == max(gaps)
        assert row['status'] == ('EXACT_FULL_SUPPORT_VALUE' if max(gaps) == 0 else 'POSITIVE_CERTIFIED_GAP')


def discovery(oracles, policies):
    maxima, candidates = {}, []
    for ai, arm in enumerate(record.ARMS):
        used = {o['policy_ids'][arm] for o in oracles}
        choices = [p for p in policies if p['policy_id'] in used]
        samples = sorted((o['cold_weight'], o['values'][arm]) for o in oracles)
        knots = {p for p, v in samples}
        for i, a in enumerate(choices):
            c, w = a['branch_cost_kwh']
            for b in choices[i + 1:]:
                d, z = b['branch_cost_kwh']
                den = c - w - d + z
                if den:
                    x = (z - w) / den
                    if 0 < x < 1:
                        knots.add(x)
        gaps = []
        for x in sorted(knots):
            if any(p == x for p, v in samples):
                lower = next(v for p, v in samples if p == x)
            else:
                a, va = max(p for p in samples if p[0] < x)
                b, vb = min(p for p in samples if p[0] > x)
                lower = ((b - x) * va + (x - a) * vb) / (b - a)
            gap = min(record.line(p, x) for p in choices) - lower
            assert gap >= 0
            gaps.append(gap)
            if gap:
                candidates.append((gap, -x, -ai, x))
        maxima[arm] = max(gaps)
    return maxima, max(candidates)[3] if candidates else None


def validate_report(r, settings, pin):
    v = record.parent_module('verification')
    v.independent_process()
    assert not any(getattr(m, '__file__', None) and Path(m.__file__).resolve() == record.HERE / 'study.py' for m in list(sys.modules.values()))
    lead = record.lead()
    by, tails, cases, admission, old = lead.sources(settings)
    assert r['composition_admission'] == admission and r['version'] == record.VERSION and r['status'] == 'PASS' and r['freeze_sha256'] == pin
    cold, warm = [record.common.tail_card(tails[4, b]) for b in record.BRANCHES]
    assert [o['cold_weight'] for o in r['oracles'][:3]] == [Q(1, 2), Q(0), Q(1)]
    assert len({o['cold_weight'] for o in r['oracles']}) == len(r['oracles'])
    policies = r['policies']
    assert [p['policy_id'] for p in policies] == list(range(len(policies)))
    assert len({(p['arm'], *p['branch_cost_kwh']) for p in policies}) == len(policies)
    checker = record.common.module('_noisy_full_witness_check', record.OWNER / 'docs/results/2026/11-17/check_continuous_battery_feasibility_v1.py')
    tally = {'exact_bus_quarters_checked': 0, 'thermal_hours_checked': 0, 'thermal_scalar_comparisons': 0, 'maximum_thermal_discrepancy': 0.}
    for policy in policies:
        assert policy['arm'] in record.ARMS and policy['both_native_thermal_replays_valid'] is True and len(policy['branch_paths']) == 2
        expanded = []
        for bi, branch in enumerate(record.BRANCHES):
            full = lead.expand(policy['branch_paths'][bi], cases[4, branch])
            thermal = record.common.inputs.inherited().predecessor().replay_thermal_path(cases[4, branch]['case'], full)
            assert thermal['valid'] and full['imported_energy_kwh'] == policy['branch_cost_kwh'][bi]
            checker.witness(record.common.adapt(full, thermal), cases[4, branch]['case'], cases[4, branch]['base_frames'], tally)
            if policy['arm'] == 'quarter_kwh_lattice':
                assert all((x * 4).denominator == 1 for x in full['battery_energy_kwh'])
            s, e = full['thermal_states'][24], full['battery_energy_kwh'][96]
            assert sum((q['action']['imported_kw'] / 4 for q in full['quarters'][96:]), Q(0)) == record.common.scalar(tails[4, branch], policy['arm'], 24, s, e)
            expanded.append(full)
        record.common.same_prefix(*expanded)
        assert record.common.observations(cases[4, record.BRANCHES[0]])[:24] == record.common.observations(cases[4, record.BRANCHES[1]])[:24]
    checks, terminal_checks, total = [], [], 0
    for oi, oracle in enumerate(r['oracles']):
        weight = oracle['cold_weight']
        assert oracle['oracle_id'] == oi and 0 <= weight <= 1
        receipt = oracle['certificate']
        if weight == Q(1, 2):
            assert receipt is None and oracle['reuse'] == 'accepted parent full-support mean'
            result = old[4, 'causal']
        else:
            assert receipt['file'] == 'weight-' + str(len(checks)).zfill(2) + '.json.xz'
            raw, pool, data = archive.read(receipt['file'], receipt)
            assert data['cold_weight'] == weight and data['grid_limit_kw'] == 4 and set(data) == {'cold_weight', 'grid_limit_kw', 'result'}
            assert receipt['complete_quarter_edge_proof_retained'] is True and oracle['reuse'] == 'new complete prefix proof'
            total += len(raw)
            result = record.restore(data['result'])
        functions, grids = result['layers'][24], result['lattice'][24]
        count = 0
        for state in range(7):
            candidates = []
            for a, b, m, c in cold[0][state]:
                for x, y, n, d in warm[0][state]:
                    low, high = max(a, x), min(b, y)
                    if low <= high:
                        candidates.append((low, high, weight * m + (1 - weight) * n, weight * c + (1 - weight) * d))
            count += v.vertices.verify_envelope(functions[state], candidates)
            expected_grid = tuple(None if a is None or b is None else weight * a + (1 - weight) * b for a, b in zip(cold[1][state], warm[1][state], strict=True))
            assert grids[state] == expected_grid
        terminal_checks.append(count)
        if receipt is not None:
            checks.append(v.verify_prefix(result, by['heating-mild', 4]['blocks'][:24], (functions, grids)))
        for arm in record.ARMS:
            value = record.common.scalar(result, arm)
            policy = next(p for p in policies if p['policy_id'] == oracle['policy_ids'][arm])
            assert policy['arm'] == arm and record.line(policy, weight) == value == oracle['values'][arm]
    assert total <= settings['compressed_certificate_total_cap']
    for policy in policies:
        first = next(o for o in r['oracles'] if policy['policy_id'] in o['policy_ids'].values())
        assert policy['first_discovered_at'] == first['cold_weight']
    assert len(r['discovery_steps']) == len(r['oracles']) - 2
    for si, step in enumerate(r['discovery_steps']):
        maxima, candidate = discovery(r['oracles'][:3 + si], policies)
        assert step == {'step': si, 'maximum_gap_kwh': maxima, 'next_cold_weight': candidate}
        if si < len(r['discovery_steps']) - 1:
            assert candidate == r['oracles'][3 + si]['cold_weight']
        else:
            assert candidate is None or len(checks) == settings['maximum_new_oracle_weights']
    for arm in record.ARMS:
        check_cover(r['posterior_cover'], r['oracles'], policies, arm)
    parent = {arm: [record.common.scalar(old[4, b], arm) for b in record.BRANCHES] for arm in record.ARMS}
    assert r['parent_oracle_branch_costs_kwh'] == parent
    channel, summary, endpoints = [], [], []
    for rho in map(Q, settings['reliabilities']):
        for signal in [0, 1]:
            for bi in [0, 1]:
                channel.append({'signal': signal, 'branch': bi, 'joint_mass': (rho if signal == bi else 1 - rho) / 2,
                    'posterior_cold': rho if signal == 0 else 1 - rho, 'reliability': rho})
        for grid in [4, 2]:
            for arm in record.ARMS:
                if grid == 2:
                    assert record.common.scalar(old[2, 'heating-cold'], arm) is None
                    bounds, status = None, 'INFEASIBLE_POSITIVE_SUPPORT'
                elif rho == 1:
                    value = sum(parent[arm]) / 2
                    bounds, status = [value, value], 'PERFECT_SIGNAL_SUPPORT_REDUCED'
                else:
                    values = [point(r['posterior_cover'], arm, x) for x in [rho, 1 - rho]]
                    bounds = [(values[0][i] + values[1][i]) / 2 for i in [0, 1]]
                    status = 'EXACT_NOISY_SIGNAL_VALUE' if bounds[0] == bounds[1] else 'BOUNDED_NOISY_SIGNAL_VALUE'
                summary.append({'reliability': rho, 'grid_limit_kw': grid, 'arm': arm, 'status': status, 'expected_import_kwh_interval': bounds})
    for arm in record.ARMS:
        left, right = point(r['posterior_cover'], arm, Q(0)), point(r['posterior_cover'], arm, Q(1))
        perfect = sum(parent[arm]) / 2
        endpoints.append({'arm': arm, 'near_perfect_limit_kwh_interval': [(left[i] + right[i]) / 2 for i in [0, 1]],
            'perfect_signal_import_kwh': perfect, 'support_jump_kwh_interval': [(left[i] + right[i]) / 2 - perfect for i in [0, 1]]})
    assert r['channel_roles'] == channel and r['summary'] == summary and r['support_endpoint'] == endpoints
    marginals = [{'grid_limit_kw': g, 'arm': arm, 'branch': b, 'optimum_import_kwh': record.common.scalar(old[g, b], arm),
        'status': 'INFEASIBLE' if record.common.scalar(old[g, b], arm) is None else 'REUSED_ATTAINING_ORACLE'}
        for g in [4, 2] for arm in record.ARMS for b in record.BRANCHES]
    assert r['source_branch_oracle_roles'] == marginals
    counts = {'posterior_oracle_weights': len(r['oracles']), 'new_prefix_certificates': len(checks), 'reused_prefix_certificates': 1,
        'feasible_affine_policy_vectors': len(policies), 'cover_intervals': len(r['posterior_cover']),
        'exact_cover_intervals': sum(row['maximum_gap_kwh'] == 0 for row in r['posterior_cover']), 'summary_roles': len(summary),
        'channel_joint_mass_roles': len(channel), 'compressed_scientific_bytes': total}
    assert r['counts'] == counts and r['all_posterior_weights_globally_resolved'] == all(row['maximum_gap_kwh'] == 0 for row in r['posterior_cover'])
    assert r['two_kW_positive_support'] == 'INFEASIBLE_BY_REUSED_COLD_ORACLE_PROOF'
    assert r['new_measurements'] == 0 and r['probabilities_are_authored'] is True and r['physical_validation'] is False and r['empirical_forecast_skill_established'] is False and r['operating_authority'] == 'none'
    assert set(r) == {'version', 'status', 'freeze_sha256', 'composition_admission', 'oracles', 'policies', 'discovery_steps', 'posterior_cover', 'summary', 'support_endpoint', 'parent_oracle_branch_costs_kwh', 'source_branch_oracle_roles', 'channel_roles', 'counts', 'all_posterior_weights_globally_resolved', 'two_kW_positive_support', 'new_measurements', 'probabilities_are_authored', 'physical_validation', 'empirical_forecast_skill_established', 'operating_authority'}
    v.independent_process()
    tally.pop('maximum_thermal_discrepancy')
    return {'version': record.VERSION, 'status': 'PASS', 'freeze_sha256': pin, 'study_sha256': record.sha(record.HERE / 'results/study.json'),
        'counts': counts, 'new_global_prefix_checks': checks, 'weighted_terminal_checks': terminal_checks, 'witness_checks': tally,
        'complete_interval_covers_verified': True, 'independent_discovery_and_signal_arithmetic': True,
        'primary_optimizer_imported': False, 'source_suffix_and_mean_proofs_globally_recomputed': False,
        'physical_validation': False, 'new_measurements': 0, 'formal_proof_checker': False, 'operating_authority': 'none'}


@lru_cache(maxsize=1)
def certified(pin, study_sha):
    assert record.sha(record.HERE / 'results/study.json') == study_sha
    r = record.load(record.HERE / 'results/study.json')
    return r, validate_report(r, record.checked(pin), pin)


def verify(report, pin, study_sha):
    original, result = certified(pin, study_sha)
    if record.encoded(report) != record.encoded(original):
        raise ValueError('report differs from independently certified complete source report')
    return result


if __name__ == '__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('mode', choices=['capture', 'replay'])
    cli.add_argument('--freeze-sha256', required=True)
    cli.add_argument('--study-sha256', required=True)
    cli.add_argument('--audit-sha256')
    a = cli.parse_args()
    target = record.HERE / 'results/audit.json'
    if a.mode == 'capture':
        record.write(record.HERE / 'results/first-audit-attempt.json', {'freeze_sha256': a.freeze_sha256, 'preserve_on_failure': True})
    elif record.sha(target) != a.audit_sha256:
        raise ValueError('external audit identity')
    try:
        result = verify(record.load(record.HERE / 'results/study.json'), a.freeze_sha256, a.study_sha256)
        if a.mode == 'capture':
            record.write(target, result)
        elif target.read_bytes() != record.encoded(result):
            raise ValueError('exact independent audit replay')
        print({'status': 'PASS', 'counts': result['counts'], 'audit_sha256': record.sha(target)})
    except Exception as e:
        path = record.HERE / ('results/first-failure-audit-' + a.mode + '.json')
        if not path.exists():
            record.write(path, {'status': 'FAIL', 'exception': type(e).__name__, 'reason': str(e), 'freeze_sha256': a.freeze_sha256})
        raise
