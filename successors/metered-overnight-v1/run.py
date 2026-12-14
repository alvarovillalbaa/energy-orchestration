"""Replay daily-empty, overnight and observed-flow battery decisions."""

import argparse
from collections import Counter
from fractions import Fraction as Q
import json

from dispatch import optimum, rules
from source import HERE, admitted, digest, encoded, episodes, need


def analyze(p, pin, spells, previous):
    factor, power, eta = (Q(p[name]) for name in ('target_peak_fraction','power_kW','one_way_efficiency'))
    threshold = Q(p['first_day_import_ceiling_kW'])
    reports = []
    for site, days in spells:
        work = {}
        for label in p['battery_capacity_kWh']:
            cap = Q(label)
            baseline = [day.label for day in days if day.peak > 0 and
                        day.daily_capacity is not None and day.daily_capacity <= cap]
            free = optimum(days, cap, power, eta, factor)
            preserve = optimum(days, cap, power, eta, factor, preserve=True)
            self_use = rules(days, cap, power, eta, factor, threshold, True)
            prior = rules(days, cap, power, eta, factor, threshold, False)
            need(len(baseline) <= preserve['hits'] <= free['hits'] and
                 max(self_use['hits'], prior['hits']) <= free['hits'], 'nested attainability and oracle bound')
            work[label] = {'daily_empty': baseline, 'oracle': free, 'oracle_preserve': preserve,
                           'self_consumption': self_use, 'previous_day_threshold': prior}
        reports.append({'site': site, 'days': [day.label for day in days],
                        'positive_peak_days': sum(d.peak > 0 for d in days), 'capacity': work})
    def summarize(subset):
        result = {label: Counter() for label in p['battery_capacity_kWh']}
        for row in subset:
            for label, cards in row['capacity'].items():
                result[label]['daily_empty'] += len(cards['daily_empty'])
                for key in ('oracle','oracle_preserve','self_consumption','previous_day_threshold'):
                    result[label][key] += cards[key]['hits']
        return dict(result)
    counts = {'site_days': previous['counts']['day_roles'], 'unavailable_days':
              previous['counts']['day_roles']-previous['counts']['complete_days'],
              'complete_days': previous['counts']['complete_days'],
              'positive_peak_days': sum(row['positive_peak_days'] for row in reports),
              'runs': len(reports), 'longest_run_days': max(len(row['days']) for row in reports)}
    return {'status': 'PASS', 'version': p['version'], 'freeze_sha256': pin, 'counts': counts,
            'runs': reports, 'pooled': summarize(reports),
            'by_site': {site: summarize([r for r in reports if r['site']==site])
                        for site in sorted({r['site'] for r in reports})}}


def main():
    from overnight_audit import audit

    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('mode',choices=('capture','replay'))
    cli.add_argument('--freeze-sha256',required=True)
    args = cli.parse_args()
    frozen, pin = HERE/'freeze.json', args.freeze_sha256
    need(digest(frozen) == pin, 'externally pinned design')
    freeze, p = [json.loads((HERE/name).read_bytes()) for name in ('freeze.json','protocol.json')]
    need(freeze['version'] == p['version'] and freeze['before_first_calculation'], 'same frozen protocol')
    for name, sha in freeze['files_sha256'].items():
        need(digest(HERE/name) == sha, f'unchanged registered file {name}')
    capture, out = args.mode == 'capture', HERE/'results'

    def retain(name, value):
        path = out/f'{name}.json'
        body = encoded(value)
        if capture:
            with path.open('xb') as stream:
                stream.write(body)
        else:
            need(path.read_bytes() == body, f'exact replay {name}')

    if capture:
        out.mkdir()
        retain('first-attempt', {'freeze_sha256': pin, 'exclusive': True})
    bundle = admitted(p)
    spells = episodes(p, bundle)
    result = analyze(p, pin, spells, bundle[1])
    retain('study', result)
    retain('audit', audit(p, bundle, result))
    print(json.dumps({'status': 'PASS', 'counts': result['counts'],
                      'scientific_sha256': {k: digest(out/f'{k}.json') for k in ('study','audit')}}))


if __name__ == '__main__':
    main()
