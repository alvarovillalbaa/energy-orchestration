"""Bind the release and retain every nominal-hour refusal."""

from collections import Counter
import csv
from datetime import date, datetime, time, timedelta, timezone
from fractions import Fraction as Q
from hashlib import file_digest, sha256
from itertools import groupby
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
ONE_HOUR = timedelta(hours=1)


def need(condition, detail):
    if not condition:
        raise ValueError(detail)


def digest(path):
    with path.open('rb') as stream:
        return file_digest(stream, 'sha256').hexdigest()


def encoded(value):
    return (json.dumps(value, sort_keys=True, separators=(',', ':'), default=str) + '\n').encode()


def window(p):
    return tuple(datetime.combine(date.fromisoformat(p[name]), time(0), timezone.utc)
                 for name in ('date_start_utc', 'date_end_exclusive_utc'))


def fields(p):
    return [f'{site}_grid_{direction}' for site in p['sites'] for direction in ('import', 'export')]


def release(p, receipt):
    files = {}
    for role, card in receipt['bodies'].items():
        path = HERE / card['path']
        need(path.stat().st_size == card['bytes'] and digest(path) == card['sha256'], f'unchanged body {role}')
        files[role] = path
    meta = json.loads(files['metadata'].read_bytes())
    need(meta['version'] == p['dataset_version'] and meta['licenses'][0]['id'] == receipt['license'],
         'same published dataset and license')
    definitions = {field['name']: field for field in meta['schemas']['60min']['fields']}
    sites = sorted(name.removesuffix('_grid_import') for name in definitions
                   if '_residential' in name and name.endswith('_grid_import') and
                   all(name.removesuffix('_grid_import') + suffix in definitions for suffix in ('_grid_export', '_pv')))
    need(sites == p['sites'] and all(definitions[name]['unit'] == 'kWh' for name in fields(p)),
         'complete residential grid and PV cohort in documented units')
    processing = json.loads(files['processing'].read_bytes())
    cells = [''.join(cell['source']) for cell in processing['cells']]
    need(any("resample('60min').last()" in c and 'resample_markers' in c for c in cells),
         'publisher documents last register reading and resampled markers')
    return files['hourly']


def parse(path, p):
    start, stop = window(p)
    selected = fields(p)
    chosen = set(map(str.casefold, selected))
    rows = {}
    previous = None
    count = 0
    with path.open(newline='', encoding='utf-8-sig') as stream:
        reader = csv.DictReader(stream)
        header = reader.fieldnames
        need(len(set(header)) == len(header) and {'utc_timestamp', 'interpolated', *selected} <= set(header),
             'exact source column names')
        for row in reader:
            count += 1
            t = datetime.fromisoformat(row['utc_timestamp'])
            need(t.utcoffset() == timedelta(0) and t == t.replace(minute=0, second=0, microsecond=0) and
                 (previous is None or previous < t), 'strict nominal-hour UTC ordering')
            previous = t
            if start-ONE_HOUR <= t < stop:
                values = {name: Q(row[name]) if row[name].strip() else None for name in selected}
                markers = chosen.intersection(re.findall(r'[a-z0-9_]+', row['interpolated'].casefold()))
                rows[t] = values, markers
    return rows, count


def pair(rows, t, names):
    left, right = rows.get(t-ONE_HOUR), rows.get(t)
    if left is None or right is None:
        return 'absent_label', None
    endpoints = [(left[0][name], right[0][name]) for name in names]
    if any(a is None or b is None for a, b in endpoints):
        return 'missing_counter', None
    if any(name.casefold() in left[1] or name.casefold() in right[1] for name in names):
        return 'flagged_interpolation', None
    diffs = tuple(b-a for a, b in endpoints)
    if min(diffs) < 0:
        return 'decreasing_counter', None
    return 'usable', diffs


def cohort(p, rows, count):
    start, stop = window(p)
    hours = int((stop-start) // ONE_HOUR)
    times = [start+i*ONE_HOUR for i in range(hours)]
    disposition = Counter()
    kept = []
    mask = sha256()
    for site in p['sites']:
        names = [f'{site}_grid_{s}' for s in ('import', 'export')]
        for day, stamps in groupby(times, key=datetime.date):
            entries = []
            flags = Counter()
            for t in stamps:
                tag, values = pair(rows, t, names)
                flags[tag] += 1
                disposition[tag] += 1
                entries.append(values)
                mask.update(encoded([site, t.isoformat(), tag, values]))
            need(len(entries) == 24, 'whole UTC day')
            kept.append((site, day.isoformat(), dict(flags), entries if None not in entries else None))
    counts = {'source_rows': count, 'day_roles': len(kept), 'selected_hour_roles': len(p['sites'])*hours,
              'complete_days': sum(row[-1] is not None for row in kept), 'hour_dispositions': dict(disposition)}
    return kept, counts, mask.hexdigest()
