"""Complete exact posterior and reliability functions,without new solves."""
import argparse
import csv
from fractions import Fraction as Q
import hashlib
import io
from pathlib import Path
import sys

OWNER = Path(__file__).resolve().parents[1]
STAGE = OWNER/'successors/posterior-closure-v1.0.1'
OUT = OWNER/'docs/results/2026/11-21'
sys.path.insert(0, str(STAGE))
import record

PINS = {'freeze.json': 'b789c0f1c0902b6199e1536343164aa5a54edf54afddb7303a0898585201d6a2',
    'results/study.json': 'cc7dbb8ed6b414b2a72b3c24a895e14948341d14c7ac8cd1355644432ed52942',
    'results/audit.json': '7738a9436577520b760f8818ab8ec4695084539b3b92683d0125115d18258535'}


def csv_bytes(rows):
    stream = io.StringIO(newline='')
    writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue().encode()


def pieces(rows, arm):
    result = []
    for row in [r for r in rows if r['arm'] == arm]:
        assert row['maximum_gap_kwh'] == 0 and row['lower_slope'] == row['upper_slope'] and row['lower_intercept'] == row['upper_intercept']
        item = {'arm': arm, 'left': row['left'], 'right': row['right'], 'slope': row['lower_slope'], 'intercept': row['lower_intercept']}
        if result and result[-1]['right'] == item['left'] and all(result[-1][k] == item[k] for k in ['slope', 'intercept']):
            result[-1]['right'] = item['right']
        else:
            result.append(item)
    return result


def active(rows, x):
    return next(r for r in rows if r['left'] <= x <= r['right'])


def reliability(rows, arm):
    knots = {Q(1, 2), Q(1)}
    for r in rows:
        for x in [r['left'], r['right']]:
            if Q(1, 2) < x < 1:
                knots.add(x)
            if Q(1, 2) < 1-x < 1:
                knots.add(1-x)
    result = []
    for left, right in zip(sorted(knots), sorted(knots)[1:]):
        middle = (left+right)/2
        a, b = active(rows, middle), active(rows, 1-middle)
        result.append({'arm': arm, 'left_reliability': left, 'right_reliability': right,
            'slope_kwh': (a['slope']-b['slope'])/2, 'intercept_kwh': (a['intercept']+b['slope']+b['intercept'])/2})
    return result


def analyze():
    record.checked(PINS['freeze.json'])
    assert all(record.sha(STAGE/n) == value for n, value in PINS.items())
    study = record.load(STAGE/'results/study.json')
    old = record.accepted()
    assert study['all_posterior_weights_globally_resolved'] is True
    curves = [r for arm in record.ARMS for r in pieces(study['posterior_cover'], arm)]
    signal = [r for arm in record.ARMS for r in reliability([c for c in curves if c['arm'] == arm], arm)]
    knots = sorted({x for r in curves for x in [r['left'], r['right']]})
    differences = []
    for left, right in zip(knots, knots[1:]):
        a, b = [active([r for r in curves if r['arm'] == arm], (left+right)/2) for arm in record.ARMS]
        differences.append({'left': left, 'right': right, 'lattice_minus_continuous_left_kwh': (b['slope']-a['slope'])*left+b['intercept']-a['intercept'],
            'lattice_minus_continuous_right_kwh': (b['slope']-a['slope'])*right+b['intercept']-a['intercept']})
    assert all(min(r['lattice_minus_continuous_left_kwh'], r['lattice_minus_continuous_right_kwh']) >= 0 for r in differences)
    oracles = [{'oracle_id': o['oracle_id'], 'cold_weight': o['cold_weight'], **o['values'],
        'compressed_pool_bytes': o['certificate']['compressed_bytes']} for o in study['additional_oracles']]
    summaries = [{k: v for k, v in row.items() if k != 'expected_import_kwh_interval'}|
        {'expected_import_lo_kwh': None if row['expected_import_kwh_interval'] is None else row['expected_import_kwh_interval'][0],
         'expected_import_hi_kwh': None if row['expected_import_kwh_interval'] is None else row['expected_import_kwh_interval'][1]} for row in study['summary']]
    tables = {'posterior-closure-cover.csv': study['posterior_cover'], 'posterior-closure-active-pieces.csv': curves,
        'posterior-closure-reliability.csv': signal, 'posterior-closure-domain-difference.csv': differences,
        'posterior-closure-additional-oracles.csv': oracles, 'posterior-closure-summaries.csv': summaries}
    payloads = {name: csv_bytes(rows) for name, rows in tables.items()}
    old_gap_count = sum(r['maximum_gap_kwh'] > 0 for r in old['posterior_cover'])
    unchanged_caps = study['summary'] == old['summary'] and study['support_endpoint'] == old['support_endpoint']
    result = {'status': 'PASS', 'version': record.VERSION, 'pins': PINS, 'counts': study['counts'],
        'old_positive_gap_intervals': old_gap_count, 'remaining_positive_gap_intervals': 0,
        'complete_domain_value_functions_equal': all(r['lattice_minus_continuous_left_kwh'] == r['lattice_minus_continuous_right_kwh'] == 0 for r in differences),
        'maximum_lattice_import_excess_kwh': max(max(r['lattice_minus_continuous_left_kwh'], r['lattice_minus_continuous_right_kwh']) for r in differences),
        'active_piece_counts': {arm: sum(r['arm'] == arm for r in curves) for arm in record.ARMS},
        'reliability_piece_counts': {arm: sum(r['arm'] == arm for r in signal) for arm in record.ARMS},
        'all_reliability_slopes_nonpositive': all(r['slope_kwh'] <= 0 for r in signal),
        'registered_summary_and_support_roles_unchanged': unchanged_caps,
        'literal_perfect_endpoint_matches_full_support_limit': all(r['support_jump_kwh_interval'] == [0, 0] for r in study['support_endpoint']),
        'additional_weights': [o['cold_weight'] for o in study['additional_oracles']],
        'CSV': {n: {'sha256': hashlib.sha256(raw).hexdigest(), 'bytes': len(raw), 'rows': len(tables[n]),
            'cells': sum(len(row) for row in tables[n])} for n, raw in payloads.items()},
        'new_policies_needed': len(study['additional_policies']) > 0, 'all_optimal_policies_enumerated': False,
        'feasible_sets_proved_equal': False, 'physical_validation': False, 'empirical_forecast_skill_established': False}
    return result, payloads


if __name__ == '__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('--check', action='store_true')
    args = cli.parse_args()
    result, payloads = analyze()
    payloads['posterior-closure-analysis.json'] = record.encoded(result)
    for name, raw in payloads.items():
        if args.check:
            assert (OUT/name).read_bytes() == raw, name
        else:
            with (OUT/name).open('xb') as stream:
                stream.write(raw)
    print(record.encoded({k: result[k] for k in ['status', 'counts', 'CSV', 'complete_domain_value_functions_equal', 'active_piece_counts', 'reliability_piece_counts']}).decode(), end='')
