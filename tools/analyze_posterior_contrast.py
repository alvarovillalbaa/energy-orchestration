"""Posthoc exact affine-domain contrast from the frozen closed value curves."""
import argparse
import csv
from fractions import Fraction as Q
from pathlib import Path
import analyze_posterior_closure as base

OUT, STAGE, record = base.OUT, base.STAGE, base.record


def out9(value):
    value = Q(value)
    n = 10**9
    lo, hi = value.numerator*n//value.denominator, -((-value.numerator*n)//value.denominator)
    return [str(x//n)+'.'+str(x % n).zfill(9) for x in [lo, hi]]


def analyze():
    analysis, payloads = base.analyze()
    assert (OUT/'posterior-closure-analysis.json').read_bytes() == record.encoded(analysis)
    files = ['posterior-closure-active-pieces.csv', 'posterior-closure-reliability.csv', 'posterior-closure-domain-difference.csv']
    for name in files:
        assert (OUT/name).read_bytes() == payloads[name]
    with (OUT/files[2]).open(newline='') as stream:
        differences = list(csv.DictReader(stream))
    lo = Q(differences[0]['lattice_minus_continuous_left_kwh'])
    hi = Q(differences[-1]['lattice_minus_continuous_right_kwh'])
    offset, slope = lo, hi-lo
    posterior_checks = []
    for row in differences:
        for t, value in [('left', 'lattice_minus_continuous_left_kwh'), ('right', 'lattice_minus_continuous_right_kwh')]:
            assert Q(row[value]) == offset+slope*Q(row[t])
        posterior_checks.append({'left': Q(row['left']), 'right': Q(row['right']), 'affine_difference_verified': True})
    constant = (lo+hi)/2
    with (OUT/files[1]).open(newline='') as stream:
        signal = list(csv.DictReader(stream))
    arms = [[r for r in signal if r['arm'] == arm] for arm in record.ARMS]
    signal_checks = []
    for a, b in zip(*arms, strict=True):
        assert (a['left_reliability'], a['right_reliability']) == (b['left_reliability'], b['right_reliability'])
        assert Q(b['slope_kwh'])-Q(a['slope_kwh']) == 0
        assert Q(b['intercept_kwh'])-Q(a['intercept_kwh']) == constant
        signal_checks.append({'left_reliability': Q(a['left_reliability']), 'right_reliability': Q(a['right_reliability']),
            'constant_difference_verified': True})
    assert analysis['literal_perfect_endpoint_matches_full_support_limit']
    result = {'status': 'PASS', 'version': 'en03/posterior-domain-contrast/1.0.0', 'posthoc_identity_readback': True,
        'scientific_pins': base.PINS, 'parent_analysis_sha256': record.sha(OUT/'posterior-closure-analysis.json'),
        'table_bindings': {name: record.sha(OUT/name) for name in files},
        'posterior_difference_intercept_kwh': offset, 'posterior_difference_slope_kwh': slope,
        'symmetric_signal_expected_import_difference_kwh': constant,
        'expected_difference_outward9_kwh': out9(constant),
        'posterior_difference_min_outward9_kwh': out9(lo), 'posterior_difference_max_outward9_kwh': out9(hi),
        'posterior_segment_checks': posterior_checks, 'signal_segment_checks': signal_checks,
        'complete_posterior_values_equal': False, 'complete_information_value_functions_equal': True,
        'information_value_definition': 'E(1/2)-E(rho),for the same full-support signal problem;literal perfect endpoint included because both source jumps are zero',
        'grid_limit_kw': 4, 'units': {'energy': 'kWh', 'posterior': '1', 'signal_reliability': '1'},
        'new_oracle_queries': 0, 'new_observations': 0, 'physical_validation': False, 'native_admission': False,
        'limits': 'Posthoc algebraic consequence of the same frozen exposed benchmark. No generic equality of battery information value,physical energy-saving prediction,feasible-set equality or all-policy enumeration.'}
    return result


if __name__ == '__main__':
    cli = argparse.ArgumentParser()
    cli.add_argument('--check', action='store_true')
    args = cli.parse_args()
    result = analyze()
    target = OUT/'posterior-closure-domain-contrast.json'
    if args.check:
        assert target.read_bytes() == record.encoded(result)
    else:
        record.write(target, result)
    print(record.encoded({k: result[k] for k in ['status', 'expected_difference_outward9_kwh', 'complete_information_value_functions_equal']}).decode(), end='')
