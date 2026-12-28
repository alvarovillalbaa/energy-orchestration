"""Continue the maximum-gap rule from all13accepted source weights."""
import argparse
from fractions import Fraction as Q
import time
import archive
import kernel
import record


def run(settings, pin, replay=False):
    old = record.accepted()
    frontier = record.frontier()
    planner = record.parent_module('planner')
    lead = record.lead()
    by, tails, cases, admission, source_prefixes = lead.sources(settings)
    assert admission == old['composition_admission']
    # Complete source bodies reopen in place;none is re-emitted or called a new solve.
    reopened = [record.old_payload(o) for o in old['oracles']]
    assert len(reopened) == 13
    assert all(record.common.scalar(source_prefixes[4, 'causal'], arm) == old['oracles'][0]['values'][arm] for arm in record.ARMS)
    cold, warm = [record.common.tail_card(tails[4, branch]) for branch in record.BRANCHES]
    oracles, policies = list(old['oracles']), list(old['policies'])
    additional_oracles, additional_policies, steps = [], [], []
    began = time.monotonic()
    while True:
        covers = [r for arm in record.ARMS for r in frontier.cover(oracles, policies, arm)]
        candidate = frontier.next_weight(covers)
        used = sum(o['certificate']['compressed_bytes'] for o in additional_oracles)
        reason = kernel.stop(candidate, len(additional_oracles), used, settings)
        steps.append({'step': len(steps), 'maximum_gap_kwh': {arm: max(r['maximum_gap_kwh'] for r in covers if r['arm'] == arm) for arm in record.ARMS},
            'next_cold_weight': candidate, 'new_compressed_bytes_before_call': used, 'stop_reason': reason})
        if reason is not None:
            break
        if time.monotonic()-began > settings['refinement_seconds_cap']:
            raise TimeoutError('registered refinement phase wall cap')
        if any(o['cold_weight'] == candidate for o in oracles):
            raise ValueError('adaptive point duplicates an accepted oracle')
        result = planner.solve(by['heating-mild', 4]['blocks'][:24], kernel.weighted(cold, warm, candidate, planner.value))
        receipt = archive.store('weight-'+str(len(additional_oracles)).zfill(2)+'.json.xz',
            {'grid_limit_kw': 4, 'cold_weight': candidate, 'result': result}, settings, replay)
        row = {'oracle_id': len(oracles), 'cold_weight': candidate, 'certificate': receipt, 'values': {}, 'policy_ids': {},
            'reuse': 'new complete prefix proof'}
        for arm in record.ARMS:
            optimum = record.common.scalar(result, arm)
            if optimum is None:
                raise ValueError('unexpected infeasible4kWfull support')
            prefix = planner.walk(result, by['heating-mild', 4]['blocks'], arm)
            paths, costs = [], []
            for branch in record.BRANCHES:
                suffix = planner.walk(tails[4, branch], cases[4, branch]['blocks'], arm, 24, 48,
                    prefix['battery_energy_kwh'][-1], prefix['thermal_states'][-1])
                full = planner.join(prefix, suffix)
                thermal = record.common.inputs.inherited().predecessor().replay_thermal_path(cases[4, branch]['case'], full)
                assert thermal['valid']
                paths.append(record.compact(full))
                costs.append(full['imported_energy_kwh'])
            assert candidate*costs[0]+(1-candidate)*costs[1] == optimum
            policy = next((p for p in policies if p['arm'] == arm and p['branch_cost_kwh'] == costs), None)
            if policy is None:
                policy = {'policy_id': len(policies), 'arm': arm, 'branch_cost_kwh': costs, 'branch_paths': paths,
                    'first_discovered_at': candidate, 'both_native_thermal_replays_valid': True}
                policies.append(policy)
                additional_policies.append(policy)
            row['values'][arm], row['policy_ids'][arm] = optimum, policy['policy_id']
        oracles.append(row)
        additional_oracles.append(row)
        print({'additional_oracle': len(additional_oracles), 'weight': str(candidate), 'new_compressed_bytes': used+receipt['compressed_bytes']}, flush=True)
    summary = frontier.summaries(covers, settings['reliabilities'], old['parent_oracle_branch_costs_kwh'])
    assert summary == old['summary']
    endpoints = []
    for arm in record.ARMS:
        left, right = frontier.at(covers, arm, Q(0)), frontier.at(covers, arm, Q(1))
        perfect = sum(old['parent_oracle_branch_costs_kwh'][arm])/2
        endpoints.append({'arm': arm, 'near_perfect_limit_kwh_interval': [(left[i]+right[i])/2 for i in [0, 1]],
            'perfect_signal_import_kwh': perfect, 'support_jump_kwh_interval': [(left[i]+right[i])/2-perfect for i in [0, 1]]})
    assert endpoints == old['support_endpoint']
    return {'version': record.VERSION, 'status': 'PASS', 'freeze_sha256': pin, 'parent_pins': record.PINS,
        'source_oracle_count': len(old['oracles']), 'source_policy_count': len(old['policies']),
        'additional_oracles': additional_oracles, 'additional_policies': additional_policies, 'discovery_steps': steps,
        'posterior_cover': covers, 'summary': summary, 'support_endpoint': endpoints,
        'channel_roles': old['channel_roles'], 'source_branch_oracle_roles': old['source_branch_oracle_roles'],
        'source_pool_readbacks': reopened, 'stop_reason': reason,
        'counts': {'posterior_oracle_weights': len(oracles), 'additional_oracle_weights': len(additional_oracles),
            'reused_oracle_weights': 13, 'feasible_affine_policy_vectors': len(policies), 'additional_policy_vectors': len(additional_policies),
            'cover_intervals': len(covers), 'exact_cover_intervals': sum(c['maximum_gap_kwh'] == 0 for c in covers),
            'positive_gap_intervals': sum(c['maximum_gap_kwh'] > 0 for c in covers), 'summary_roles': len(summary),
            'channel_joint_mass_roles': len(old['channel_roles']), 'source_branch_oracle_roles': len(old['source_branch_oracle_roles']),
            'new_compressed_scientific_bytes': used, 'reopened_source_compressed_bytes': sum(r['compressed_bytes'] for r in reopened)},
        'all_posterior_weights_globally_resolved': candidate is None,
        'two_kW_positive_support': old['two_kW_positive_support'], 'new_measurements': 0,
        'probabilities_are_authored': True, 'physical_validation': False, 'empirical_forecast_skill_established': False,
        'native_admission': False, 'operating_authority': 'none'}


if __name__ == '__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('mode', choices=['capture', 'replay'])
    cli.add_argument('--freeze-sha256', required=True)
    cli.add_argument('--study-sha256')
    args = cli.parse_args()
    settings = record.checked(args.freeze_sha256)
    target = record.HERE/'results/study.json'
    if args.mode == 'capture':
        record.write(record.HERE/'results/first-study-attempt.json', {'freeze_sha256': args.freeze_sha256, 'preserve_on_failure': True})
    elif record.sha(target) != args.study_sha256:
        raise ValueError('external study identity')
    try:
        result = run(settings, args.freeze_sha256, args.mode == 'replay')
        if args.mode == 'capture':
            record.write(target, result)
        elif target.read_bytes() != record.encoded(result):
            raise ValueError('exact study replay differs')
        print({'status': 'PASS', 'counts': result['counts'], 'study_sha256': record.sha(target)})
    except Exception as exc:
        path = record.HERE/('results/first-failure-study-'+args.mode+'.json')
        if not path.exists():
            record.write(path, {'status': 'FAIL', 'exception': type(exc).__name__, 'reason': str(exc), 'freeze_sha256': args.freeze_sha256})
        raise
