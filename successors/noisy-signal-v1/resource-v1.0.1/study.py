"""Global posterior discovery,complete Bellman tapes and feasible affine policies."""
import argparse
from fractions import Fraction as Q
import time
import archive
import frontier
import record


def weighted(cold, warm, p, value):
    a, ga = cold
    b, gb = warm
    functions = []
    for left, right in zip(a, b, strict=True):
        candidates = []
        for lo, hi, m, c in left:
            for low, high, n, d in right:
                x, y = max(lo, low), min(hi, high)
                if x <= y:
                    candidates.append((x, y, p * m + (1 - p) * n, p * c + (1 - p) * d))
        functions.append(value.envelope(candidates))
    grids = [tuple(None if x is None or y is None else p * x + (1 - p) * y for x, y in zip(left, right, strict=True)) for left, right in zip(ga, gb, strict=True)]
    return functions, grids


def run(p, pin, replay=False):
    planner = record.parent_module('planner')
    lead = record.lead()
    by, tails, cases, admission, old = lead.sources(p)
    cold, warm = [record.common.tail_card(tails[4, b]) for b in record.BRANCHES]
    policies, oracles, steps = [], [], []
    began = time.monotonic()

    def oracle(weight):
        weight = Q(weight)
        if any(o['cold_weight'] == weight for o in oracles):
            raise ValueError('duplicate adaptive oracle')
        if weight == Q(1, 2):
            result, receipt = old[4, 'causal'], None
        else:
            name = 'weight-' + str(sum(o['certificate'] is not None for o in oracles)).zfill(2) + '.json.xz'
            if archive.existing(name):
                raw, pool, prior = archive.read(name)
                assert prior['cold_weight'] == weight and prior['grid_limit_kw'] == 4
                result = record.restore(prior['result'])
            else:
                result = planner.solve(by['heating-mild', 4]['blocks'][:24], weighted(cold, warm, weight, planner.value))
            receipt = archive.store(name,
                {'grid_limit_kw': 4, 'cold_weight': weight, 'result': result}, replay)
            if sum(o['certificate']['compressed_bytes'] for o in oracles if o['certificate'] is not None) + receipt['compressed_bytes'] > p['compressed_certificate_total_cap']:
                raise ValueError('aggregate compressed certificate cap')
        row = {'oracle_id': len(oracles), 'cold_weight': weight, 'certificate': receipt, 'values': {}, 'policy_ids': {},
            'reuse': 'accepted parent full-support mean' if receipt is None else 'new complete prefix proof'}
        for arm in record.ARMS:
            optimum = record.common.scalar(result, arm)
            if optimum is None:
                raise ValueError('4kW full-support prefix unexpectedly infeasible')
            prefix = planner.walk(result, by['heating-mild', 4]['blocks'], arm)
            paths, costs = [], []
            for branch in record.BRANCHES:
                tail = planner.walk(tails[4, branch], cases[4, branch]['blocks'], arm, 24, 48,
                    prefix['battery_energy_kwh'][-1], prefix['thermal_states'][-1])
                full = planner.join(prefix, tail)
                thermal = record.common.inputs.inherited().predecessor().replay_thermal_path(cases[4, branch]['case'], full)
                assert thermal['valid']
                paths.append(record.compact(full))
                costs.append(full['imported_energy_kwh'])
            assert weight * costs[0] + (1 - weight) * costs[1] == optimum
            found = next((v for v in policies if v['arm'] == arm and v['branch_cost_kwh'] == costs), None)
            if found is None:
                found = {'policy_id': len(policies), 'arm': arm, 'branch_cost_kwh': costs, 'branch_paths': paths,
                    'first_discovered_at': weight, 'both_native_thermal_replays_valid': True}
                policies.append(found)
            row['values'][arm], row['policy_ids'][arm] = optimum, found['policy_id']
        oracles.append(row)
        print({'phase': 'posterior_oracle', 'weight': str(weight), 'new_certificates': sum(o['certificate'] is not None for o in oracles)}, flush=True)

    for weight in [Q(1, 2), Q(0), Q(1)]:
        oracle(weight)
    while True:
        covers = [r for arm in record.ARMS for r in frontier.cover(oracles, policies, arm)]
        candidate = frontier.next_weight(covers)
        gaps = {arm: max(r['maximum_gap_kwh'] for r in covers if r['arm'] == arm) for arm in record.ARMS}
        steps.append({'step': len(steps), 'maximum_gap_kwh': gaps, 'next_cold_weight': candidate})
        if candidate is None or sum(o['certificate'] is not None for o in oracles) >= p['maximum_new_oracle_weights']:
            break
        if time.monotonic() - began > p['seconds_per_phase']:
            raise TimeoutError('complete phase wall cap')
        oracle(candidate)
    parent_oracle = {arm: [record.common.scalar(old[4, b], arm) for b in record.BRANCHES] for arm in record.ARMS}
    summaries = frontier.summaries(covers, p['reliabilities'], parent_oracle)
    endpoint = []
    for arm in record.ARMS:
        a, b = frontier.at(covers, arm, Q(0)), frontier.at(covers, arm, Q(1))
        perfect = sum(parent_oracle[arm]) / 2
        endpoint.append({'arm': arm, 'near_perfect_limit_kwh_interval': [(a[i] + b[i]) / 2 for i in [0, 1]],
            'perfect_signal_import_kwh': perfect, 'support_jump_kwh_interval': [(a[i] + b[i]) / 2 - perfect for i in [0, 1]]})
    assert all(record.common.scalar(old[2, 'heating-cold'], arm) is None for arm in record.ARMS)
    return {'version': record.VERSION, 'status': 'PASS', 'freeze_sha256': pin, 'composition_admission': admission,
        'oracles': oracles, 'policies': policies, 'discovery_steps': steps, 'posterior_cover': covers,
        'summary': summaries, 'support_endpoint': endpoint, 'parent_oracle_branch_costs_kwh': parent_oracle,
        'source_branch_oracle_roles': [{'grid_limit_kw': g, 'arm': arm, 'branch': b,
            'optimum_import_kwh': record.common.scalar(old[g, b], arm),
            'status': 'INFEASIBLE' if record.common.scalar(old[g, b], arm) is None else 'REUSED_ATTAINING_ORACLE'}
            for g in [4, 2] for arm in record.ARMS for b in record.BRANCHES],
        'channel_roles': [dict(row, reliability=Q(rho)) for rho in p['reliabilities'] for row in frontier.channel(rho)],
        'counts': {'posterior_oracle_weights': len(oracles), 'new_prefix_certificates': sum(o['certificate'] is not None for o in oracles),
            'reused_prefix_certificates': 1, 'feasible_affine_policy_vectors': len(policies), 'cover_intervals': len(covers),
            'exact_cover_intervals': sum(r['maximum_gap_kwh'] == 0 for r in covers), 'summary_roles': len(summaries),
            'channel_joint_mass_roles': 4 * len(p['reliabilities']), 'compressed_scientific_bytes': sum(o['certificate']['compressed_bytes'] for o in oracles if o['certificate'] is not None)},
        'all_posterior_weights_globally_resolved': all(r['maximum_gap_kwh'] == 0 for r in covers),
        'two_kW_positive_support': 'INFEASIBLE_BY_REUSED_COLD_ORACLE_PROOF',
        'new_measurements': 0, 'probabilities_are_authored': True, 'physical_validation': False,
        'empirical_forecast_skill_established': False, 'operating_authority': 'none'}


if __name__ == '__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('mode', choices=['capture', 'replay'])
    cli.add_argument('--freeze-sha256', required=True)
    cli.add_argument('--study-sha256')
    a = cli.parse_args()
    protocol = record.checked(a.freeze_sha256)
    target = record.HERE / 'results/study.json'
    if a.mode == 'capture':
        record.write(record.HERE / 'results/first-study-attempt.json', {'freeze_sha256': a.freeze_sha256, 'preserve_on_failure': True})
    elif record.sha(target) != a.study_sha256:
        raise ValueError('external study identity')
    try:
        result = run(protocol, a.freeze_sha256, a.mode == 'replay')
        if a.mode == 'capture':
            record.write(target, result)
        elif target.read_bytes() != record.encoded(result):
            raise ValueError('exact study replay')
        print({'status': 'PASS', 'counts': result['counts'], 'study_sha256': record.sha(target)})
    except Exception as e:
        path = record.HERE / ('results/first-failure-study-' + a.mode + '.json')
        if not path.exists():
            record.write(path, {'status': 'FAIL', 'exception': type(e).__name__, 'reason': str(e), 'freeze_sha256': a.freeze_sha256})
        raise
