"""Bind the metered parent and replay every data-continuity decision."""

from collections import Counter
from datetime import date
from fractions import Fraction as Q
import json
from pathlib import Path
import sys
from typing import NamedTuple

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.parent/'metered-peak-shaving-v1'
sys.path.insert(0, str(PARENT))
import meters
from independent import increment, observations
sys.path.pop(0)

digest, encoded, need = meters.digest, meters.encoded, meters.need


class Day(NamedTuple):
    label: str
    net: tuple
    peak: Q
    daily_capacity: Q | None


def admitted(p):
    receipt_path = OWNER/'docs/results/2026/11-25/metered-peak-shaving-verification.json'
    need(digest(receipt_path) == p['source_receipt_sha256'], 'accepted parent receipt')
    for name, sha in p['source_pins'].items():
        need(digest(PARENT/name) == sha, f'unchanged parent {name}')
    verified, frozen, previous, audit = [json.loads(path.read_bytes()) for path in (
        receipt_path, PARENT/'freeze.json', PARENT/'results/study.json', PARENT/'results/audit.json')]
    need(verified['status'] == previous['status'] == audit['status'] == 'PASS' and
         previous['counts'] == audit['counts'] == verified['counts'], 'the admitted meter cohort')
    need(verified['freeze_sha256'] == previous['freeze_sha256'] == audit['freeze_sha256'] ==
         p['source_pins']['freeze.json'], 'consistent parent freeze')
    for role in ('study', 'audit'):
        need(verified['scientific_sha256'][role] == p['source_pins'][f'results/{role}.json'],
             'accepted scientific result identity')
    for name, sha in frozen['files_sha256'].items():
        need(digest(PARENT/name) == sha, f'unchanged frozen parent input {name}')
    parent, acquisition = [json.loads((PARENT/name).read_bytes()) for name in ('protocol.json','acquisition.json')]
    need(p['target_peak_fraction'] == parent['target_peak_fraction'] and
         p['power_kW'] in parent['battery_power_kW'] and
         p['one_way_efficiency'] in parent['charge_and_discharge_efficiency'],
         'same parent target, power and losses')
    return parent, previous, meters.release(parent, acquisition)


def separately_read(parent, file, previous):
    labels, n = observations(file, parent)
    need(n == previous['counts']['source_rows'], 'complete independent source count')
    start, _ = meters.window(parent)
    for archived in previous['days']:
        site, day = (archived[k] for k in ('site','day_utc'))
        origin = start + (date.fromisoformat(day)-start.date())
        fields = [site+'_grid_import', site+'_grid_export']
        flags, hourly = Counter(), []
        for i in range(24):
            role, values = increment(labels, origin+i*meters.ONE_HOUR, fields)
            flags[role] += 1
            hourly.append(values)
        yield site, day, dict(flags), hourly if None not in hourly else None


def episodes(p, bundle, independent=False):
    parent, previous, raw = bundle
    if independent:
        raw_days = separately_read(parent, raw, previous)
    else:
        raw_days, known, tape = meters.cohort(parent, *meters.parse(raw, parent))
        need(tape == previous['source_tape_sha256'] and
             all(previous['counts'][k] == v for k, v in known.items()), 'same meter inputs and quality masks')
    spells, pending = [], []
    last_id = last_day = None
    skipped = 0
    key = f"{p['power_kW']}kW_eta{p['one_way_efficiency']}"
    for input_row, old in zip(raw_days, previous['days'], strict=True):
        site, day, flags, readings = input_row
        when = date.fromisoformat(day)
        need((site, day, flags) == (old['site'], old['day_utc'], old['hour_dispositions']),
             'literal day and meter dispositions')
        if pending and (site != last_id or (when-last_day).days != 1 or readings is None):
            spells.append((last_id, pending))
            pending = []
        if readings is None:
            need(old['status'] == 'unavailable', 'same missing-data exclusion')
            skipped += 1
            continue
        net = tuple(i-e for i,e in readings)
        base = max(Q(0), *net)
        need(len(net) == 24 and old['status'] == 'scored' and base == Q(old['baseline_peak_kW']),
             'same paired nominal-hour net peak')
        minimum = old['models'][key]['minimum_capacity_kWh']
        pending.append(Day(day, net, base, None if minimum is None else Q(minimum)))
        last_id, last_day = site, when
    if pending:
        spells.append((last_id, pending))
    complete = sum(len(days) for _, days in spells)
    need(complete == previous['counts']['complete_days'] and
         skipped + complete == previous['counts']['day_roles'], 'complete inherited history')
    return spells
