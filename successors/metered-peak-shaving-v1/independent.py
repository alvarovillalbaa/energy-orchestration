"""Reparse counters and certify sizing by interval deficits and load balance."""

from collections import Counter
import csv
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from fractions import Fraction as Q
from hashlib import sha256
from itertools import accumulate, product
import re

from meters import encoded, need, window

HOUR = timedelta(seconds=3600)


def observations(path, p):
    start, end = window(p)
    payload = {}
    rows = 0
    with path.open(newline='', encoding='utf-8-sig') as stream:
        reader = csv.reader(stream)
        columns = next(reader)
        clock, flag = [columns.index(name) for name in ('utc_timestamp', 'interpolated')]
        feeds = {f'{site}_grid_{kind}': columns.index(f'{site}_grid_{kind}')
                 for site in p['sites'] for kind in ('import', 'export')}
        previous = None
        for row in reader:
            rows += 1
            at = datetime.strptime(row[clock], '%Y-%m-%dT%H:00:00Z').replace(tzinfo=timezone.utc)
            need(previous is None or at > previous, 'independent UTC ordering')
            previous = at
            if start-HOUR <= at < end:
                tags = re.split(r'[^A-Za-z0-9_]+', row[flag])
                tokens = {suffix.lower() for suffix in tags}
                selected = {}
                for name, i in feeds.items():
                    value = Q(Decimal(row[i])) if row[i].strip() else None
                    selected[name] = (value, name.lower() in tokens)
                payload[at] = selected
    return payload, rows


def increment(rows, at, names):
    if at not in rows or at-HOUR not in rows:
        return 'absent_label', None
    endpoints = [rows[t][name] for name in names for t in (at-HOUR, at)]
    if any(value is None for value, _ in endpoints):
        return 'missing_counter', None
    if any(flag for _, flag in endpoints):
        return 'flagged_interpolation', None
    a, b, c, d = [value for value, _ in endpoints]
    values = b-a, d-c
    return ('decreasing_counter', None) if min(values) < 0 else ('usable', values)


def verify_path(net, record, target, power, eta):
    shares = [max(Q(0), d-target) for d in net]
    supply = [min(power,-d)*eta if d < 0 else Q(0) for d in net]
    prefix = [Q(0), *accumulate(used/eta-source for used, source in zip(shares, supply, strict=True))]
    initial = max(prefix)
    cap_floor = max(hi-lo for i, lo in enumerate(prefix) for hi in prefix[i:])
    peak_discharge = max(shares)
    status = 'power_obstruction' if peak_discharge > power else (
        'chronology_obstruction' if initial else 'feasible')
    need(record['status'] == status and
         record['required_initial_kWh_at_empty_terminal'] == initial and
         record['required_discharge_kW'] == peak_discharge,
         'independent prefix and discharge lower bounds')
    path = record['state_witness_kWh']
    if status != 'feasible':
        need(path is None and record['minimum_capacity_kWh'] is None, 'no dispatch claimed for an obstruction')
        return None
    cap = record['minimum_capacity_kWh']
    need(len(path) == len(net)+1 and cap == cap_floor and max(path) == cap and
         min(path) == path[0] == path[-1] == 0,
         'all-interval capacity lower bound matches witness')
    for power_net, x, y in zip(net, path[:-1], path[1:], strict=True):
        delta = y-x
        if power_net < 0:
            need(0 <= delta/eta <= min(power,-power_net), 'surplus-only charge')
        else:
            withdrawn = -delta*eta
            need(0 <= withdrawn <= min(power,power_net) and power_net-withdrawn <= target,
                 'power and load balance with peak target')
    return cap


def audit(path, p, study):
    rows, source_count = observations(path, p)
    start, end = window(p)
    n = (end-start).days
    controls = {f'{power}kW_eta{eta}': (Q(power), Q(eta))
                for power, eta in product(p['battery_power_kW'], p['charge_and_discharge_efficiency'])}
    calendar = ((site, start+i*24*HOUR) for site in p['sites'] for i in range(n))
    sums = {key: Counter() for key in controls}
    local = {site:{k:Counter() for k in controls} for site in p['sites']}
    hours = Counter()
    mask = sha256()
    complete = model_cases = both = zeros = witnesses = 0
    for (site, at), day in zip(calendar, study['days'], strict=True):
        need(day['site'] == site and day['day_utc'] == at.date().isoformat(), 'unaltered site and day set')
        names = [site+'_grid_import', site+'_grid_export']
        tags = Counter()
        entries = []
        for h in range(24):
            stamp = at+h*HOUR
            status, readings = increment(rows, stamp, names)
            tags[status] += 1
            entries.append(readings)
            mask.update(encoded([site, stamp.isoformat(), status, readings]))
        hours.update(tags)
        need(dict(tags) == day['hour_dispositions'], 'every hourly refusal reproduced')
        if tags['usable'] < 24:
            need(day['status'] == 'unavailable' and not day['models'], 'no imputed dispatch')
            continue
        complete += 1
        net = [a-b for a,b in entries]
        maximum = max([Q(0), *net])
        target = maximum * Q(p['target_peak_fraction'])
        mixed = sum(min(a,b) > 0 for a,b in entries)
        both += mixed
        zeros += maximum == 0
        need(day['status'] == 'scored' and day['baseline_peak_kW'] == maximum and
             day['target_peak_kW'] == target and day['both_direction_counters_increased'] == mixed and
             day['models'].keys() == controls.keys(), 'same energy boundary and complete arm matrix')
        for key,(power,eta) in controls.items():
            card = day['models'][key]
            cap = verify_path(net, card, target, power, eta)
            passed = [x for x in p['comparison_capacity_kWh'] if cap is not None and cap <= Q(x)]
            need(card['capacity_cards_kWh'] == passed, 'same comparison capacities')
            for group in (sums[key], local[site][key]):
                group.update([card['status'], *(f'fits_{x}_kWh' for x in passed)])
            model_cases += 1
            witnesses += cap is not None
    counts = {'source_rows': source_count, 'day_roles': len(p['sites'])*n, 'selected_hour_roles': sum(hours.values()),
              'complete_days': complete, 'hour_dispositions': dict(hours), 'model_cases': model_cases,
              'zero_baseline_days': zeros, 'complete_day_hours_with_both_directions': both}
    need(study['counts'] == counts and study['source_tape_sha256'] == mask.hexdigest() and
         study['pooled'] == sums and study['by_site'] == local, 'all group summaries and source digest exact')
    return {'status': 'PASS', 'freeze_sha256': study['freeze_sha256'], 'counts': counts,
            'interval_energy_lower_bounds_checked': 325*model_cases,
            'witness_paths_checked': witnesses}
