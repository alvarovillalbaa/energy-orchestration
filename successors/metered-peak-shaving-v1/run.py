"""Exact continuous-state storage sizing using recorded nominal-hour net flow."""

import argparse
from collections import Counter
from fractions import Fraction as Q
from itertools import product
import json

from meters import HERE, cohort, digest, encoded, need, parse, release


def sizing(net, peak, power, eta, capacities):
    discharge = [max(Q(0), demand-peak) for demand in net]
    charge = [min(power, max(Q(0), -demand))*eta for demand in net]
    required = [Q(0)]*(len(net)+1)
    for i in reversed(range(len(net))):
        required[i] = max(Q(0), required[i+1]+discharge[i]/eta-charge[i])
    max_discharge = max(discharge)
    if max_discharge > power:
        status = 'power_obstruction'
    elif required[0] > 0:
        status = 'chronology_obstruction'
    else:
        status = 'feasible'
    size = max(required) if status == 'feasible' else None
    return {'status': status, 'required_discharge_kW': max_discharge,
            'required_initial_kWh_at_empty_terminal': required[0],
            'minimum_capacity_kWh': size,
            'capacity_cards_kWh': [c for c in capacities if size is not None and size <= Q(c)],
            'state_witness_kWh': required if size is not None else None}


def summarize(days, arms):
    result = {key: Counter() for key, _, _ in arms}
    for day in days:
        for key, row in day['models'].items():
            result[key][row['status']] += 1
            for cap in row['capacity_cards_kWh']:
                result[key][f'fits_{cap}_kWh'] += 1
    return {key: dict(stat) for key, stat in result.items()}


def study(p, pin, source):
    source_rows, counts, tape = source
    cards = [(f'{power}kW_eta{eta}', Q(power), Q(eta))
             for power, eta in product(p['battery_power_kW'], p['charge_and_discharge_efficiency'])]
    days = []
    cases = mixed = zero = 0
    for site, day, flags, readings in source_rows:
        row = {'site': site, 'day_utc': day, 'hour_dispositions': flags}
        if readings is None:
            days.append({**row, 'status': 'unavailable', 'models': {}})
            continue
        net = [imported-exported for imported, exported in readings]
        base = max(Q(0), *net)
        count_mixed = sum(i > 0 and e > 0 for i, e in readings)
        mixed += count_mixed
        peak = base*Q(p['target_peak_fraction'])
        models = {key: sizing(net, peak, power, eta, p['comparison_capacity_kWh']) for key, power, eta in cards}
        cases += len(models)
        zero += base == 0
        days.append({**row, 'status': 'scored', 'baseline_peak_kW': base, 'target_peak_kW': peak,
                     'both_direction_counters_increased': count_mixed, 'models': models})
    return {'status': 'PASS', 'version': p['version'], 'freeze_sha256': pin, 'source_tape_sha256': tape,
            'counts': {**counts, 'model_cases': cases, 'zero_baseline_days': zero,
                       'complete_day_hours_with_both_directions': mixed},
            'days': days, 'pooled': summarize(days, cards),
            'by_site': {site:summarize([day for day in days if day['site']==site], cards) for site in p['sites']}}


def main():
    from independent import audit

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('capture', 'replay'))
    parser.add_argument('--freeze-sha256', required=True)
    args = parser.parse_args()
    frozen, pin = HERE/'freeze.json', args.freeze_sha256
    need(pin == digest(frozen), 'externally pinned study')
    freeze, p, receipt = [json.loads((HERE/name).read_bytes()) for name in
                          ('freeze.json', 'protocol.json', 'acquisition.json')]
    need(freeze['version'] == p['version'] and freeze['before_first_calculation'], 'registered version')
    for name, sha in freeze['files_sha256'].items():
        need(digest(HERE/name) == sha, f'unchanged registered file {name}')
    raw = release(p, receipt)
    capture, out = args.mode == 'capture', HERE/'results'

    def retain(name, value):
        path = out/f'{name}.json'
        body = encoded(value)
        if capture:
            with path.open('xb') as stream:
                stream.write(body)
        else:
            need(path.read_bytes() == body, f'exact replay of {name}')

    if capture:
        out.mkdir()
        retain('first-attempt', {'freeze_sha256': pin, 'exclusive': True})
    result = study(p, pin, cohort(p, *parse(raw, p)))
    retain('study', result)
    retain('audit', audit(raw, p, result))
    print(json.dumps({'status': 'PASS', 'counts': result['counts'],
                      'scientific_sha256': {key:digest(out/f'{key}.json') for key in ('study','audit')}}))


if __name__ == '__main__':
    main()
