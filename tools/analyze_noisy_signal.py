"""Complete posterior cover,signal masses and support-endpoint presentation."""
import argparse
import ast
import csv
from fractions import Fraction as Q
import hashlib
import io
from pathlib import Path
import sys
OWNER = Path(__file__).resolve().parents[1]
BASE = OWNER / 'successors/noisy-signal-v1'
STAGE = BASE / 'resource-v1.0.1'
OUT = OWNER / 'docs/results/2026/11-20'
sys.path.insert(0, str(STAGE))
import record
import archive
FREEZE = 'de4ad9886e965d22b28ba9433b13a5b5c4ddfbf8de08afd89005d8603bd10998'


def pins():
    first = record.load(OUT / 'noisy-signal-resource-first.json')
    assert first['status'] == 'PASS' and all(c['returncode'] == 0 for c in first['checks'])
    return tuple(ast.literal_eval(c['stdout'].splitlines()[-1])[k] for c, k in zip(first['checks'], ['study_sha256', 'audit_sha256']))


def decimal(value, upper=False):
    value = Q(value) * 10**6
    n, rem = divmod(value.numerator, value.denominator)
    if upper and rem:
        n += 1
    return ('-' if n < 0 else '') + str(abs(n) // 10**6) + '.' + str(abs(n) % 10**6).zfill(6)


def csv_bytes(rows):
    stream = io.StringIO(newline='')
    columns = list(rows[0])
    writer = csv.DictWriter(stream, columns, lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue().encode()


def analyze():
    p = record.checked(FREEZE)
    study_sha, audit_sha = pins()
    assert record.sha(STAGE / 'results/study.json') == study_sha and record.sha(STAGE / 'results/audit.json') == audit_sha
    r, a = record.load(STAGE / 'results/study.json'), record.load(STAGE / 'results/audit.json')
    assert a['status'] == r['status'] == 'PASS' and a['counts'] == r['counts'] and a['study_sha256'] == study_sha
    cover = []
    for row in r['posterior_cover']:
        cover.append({**row, 'left_lower_kwh': row['lower_slope'] * row['left'] + row['lower_intercept'],
            'left_upper_kwh': row['upper_slope'] * row['left'] + row['upper_intercept'],
            'right_lower_kwh': row['lower_slope'] * row['right'] + row['lower_intercept'],
            'right_upper_kwh': row['upper_slope'] * row['right'] + row['upper_intercept'],
            'maximum_gap_up6_kwh': decimal(row['maximum_gap_kwh'], True)})
    baseline = next(o['values'] for o in r['oracles'] if o['cold_weight'] == Q(1, 2))
    summaries = []
    for row in r['summary']:
        bounds = row['expected_import_kwh_interval']
        values = {k: v for k, v in row.items() if k != 'expected_import_kwh_interval'}
        lo, hi = bounds if bounds is not None else ('', '')
        values.update(expected_import_low_kwh=lo, expected_import_high_kwh=hi,
            import_low_down6_kwh='' if bounds is None else decimal(lo), import_high_up6_kwh='' if bounds is None else decimal(hi, True),
            benefit_vs_uninformative_low_kwh='' if bounds is None else baseline[row['arm']] - hi,
            benefit_vs_uninformative_high_kwh='' if bounds is None else baseline[row['arm']] - lo)
        summaries.append(values)
    endpoints = []
    for row in r['support_endpoint']:
        endpoints.append({'arm': row['arm'], 'near_perfect_limit_low_kwh': row['near_perfect_limit_kwh_interval'][0],
            'near_perfect_limit_high_kwh': row['near_perfect_limit_kwh_interval'][1], 'perfect_signal_import_kwh': row['perfect_signal_import_kwh'],
            'support_jump_low_kwh': row['support_jump_kwh_interval'][0], 'support_jump_high_kwh': row['support_jump_kwh_interval'][1],
            'support_jump_low_down6_kwh': decimal(row['support_jump_kwh_interval'][0]), 'support_jump_high_up6_kwh': decimal(row['support_jump_kwh_interval'][1], True)})
    policies = []
    for row in r['policies']:
        path = row['branch_paths'][0]
        prefix = {'thermal_states': path['thermal_states'][:25], 'edge_ids': path['edge_ids'][:24], 'battery_energy_kwh': path['battery_energy_kwh'][:97]}
        policies.append({'policy_id': row['policy_id'], 'arm': row['arm'], 'cold_import_kwh': row['branch_cost_kwh'][0],
            'warm_import_kwh': row['branch_cost_kwh'][1], 'first_discovered_at': row['first_discovered_at'],
            'shared_prefix_sha256': record.digest(prefix), 'full_pair_sha256': record.digest(row['branch_paths'])})
    oracles = []
    catalogue = []
    for o in r['oracles']:
        receipt = o['certificate']
        if receipt is None:
            path = OWNER / 'successors/shared-prefix-dispatch-v1/results/prefix-4-causal.json.xz'
            raw, pool, data = record.common.storage.read(path)
            origin = 'ACCEPTED_PARENT_MEAN'
        else:
            raw, pool, data = archive.read(receipt['file'], receipt)
            _, path = archive.source(receipt['file'])
            origin = receipt['origin']
        catalogue.append({'oracle_id': o['oracle_id'], 'cold_weight': o['cold_weight'], 'payload_path': str(path.relative_to(OWNER)),
            'compressed_sha256': hashlib.sha256(raw).hexdigest(), 'pool_sha256': hashlib.sha256(pool).hexdigest(),
            'compressed_bytes': len(raw), 'pool_bytes': len(pool), 'origin': origin})
        for arm in record.ARMS:
            oracles.append({'oracle_id': o['oracle_id'], 'cold_weight': o['cold_weight'], 'arm': arm, 'optimal_import_kwh': o['values'][arm],
                'attaining_policy_id': o['policy_ids'][arm], 'origin': origin})
    tables = {'noisy-signal-cover.csv': cover, 'noisy-signal-summary.csv': summaries, 'noisy-signal-endpoints.csv': endpoints,
        'noisy-signal-policies.csv': policies, 'noisy-signal-oracles.csv': oracles,
        'noisy-signal-channel.csv': r['channel_roles'], 'noisy-signal-source-marginals.csv': r['source_branch_oracle_roles']}
    payloads = {n: csv_bytes(rows) for n, rows in tables.items()}
    maximum = {arm: max(row['maximum_gap_kwh'] for row in r['posterior_cover'] if row['arm'] == arm) for arm in record.ARMS}
    result = {'version': record.VERSION, 'status': 'PASS', 'pins': {'freeze': FREEZE, 'study': study_sha, 'audit': audit_sha},
        'counts': r['counts'], 'all_posterior_weights_globally_resolved': r['all_posterior_weights_globally_resolved'],
        'maximum_global_cover_gap_kwh': maximum, 'summary': summaries, 'support_endpoint': endpoints,
        'catalogue_origins': {name: sum(e['origin'] == name for e in catalogue) for name in ['ACCEPTED_PARENT_MEAN', 'FIRST_ATTEMPT_REOPENED', 'RESOURCE_SUCCESSOR_COMPUTED']},
        'CSV': {n: {'sha256': hashlib.sha256(b).hexdigest(), 'bytes': len(b), 'rows': len(tables[n]), 'columns': len(tables[n][0])} for n, b in payloads.items()},
        'CSV_rows': sum(len(v) for v in tables.values()), 'CSV_cells': sum(len(row) for rows in tables.values() for row in rows),
        'independent_exact_bus_quarters': a['witness_checks']['exact_bus_quarters_checked'],
        'independent_thermal_hours': a['witness_checks']['thermal_hours_checked'], 'limits': p['limits'],
        'new_measurements': 0, 'physical_validation': False, 'empirical_forecast_skill_established': False, 'operating_authority': 'none'}
    cat = {'version': record.VERSION, 'status': 'PASS', 'producer_freeze_sha256': FREEZE, 'study_sha256': study_sha,
        'complete_prefix_payloads': catalogue, 'new_completed_global_checks': len(a['new_global_prefix_checks']),
        'source_mean_global_proof_reused': True, 'new_measurements': 0, 'physical_validation': False}
    payloads['noisy-signal-certificate-catalogue.json'] = record.encoded(cat)
    return result, tables, payloads


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--check', action='store_true')
    args = p.parse_args()
    obj, tables, payloads = analyze()
    payloads['noisy-signal-analysis.json'] = record.encoded(obj)
    for n, b in payloads.items():
        if args.check:
            assert (OUT / n).read_bytes() == b, n
        else:
            with (OUT / n).open('xb') as stream:
                stream.write(b)
    print({'status': 'PASS', 'counts': obj['counts'], 'global_gap_kwh': {k: str(v) for k, v in obj['maximum_global_cover_gap_kwh'].items()},
        'CSV_rows': obj['CSV_rows'], 'CSV_cells': obj['CSV_cells']})
