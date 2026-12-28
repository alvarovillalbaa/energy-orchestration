"""Construct and audit the exact equal-budget ten-second timing bound."""

import argparse
from datetime import timedelta
from fractions import Fraction as Q
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
PARENT = HERE.with_name('pv-causal-window-shape-v1.0.1')
SOURCE = HERE.with_name('pv-causal-window-shape-v1')
FILES = ('README.md', 'protocol.json', 'run.py')
sys.path.insert(0, str(SOURCE))

from firm import SCALE, WH, require
from tape import days_between, read_clock, segments


def encoded(data):
    return (json.dumps(data, default=str, sort_keys=True, separators=(',', ':')) + '\n').encode()


def load(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def impose(total, first, second):
    allocations = [0] * len(first)
    for caps in (first, second):
        for i, cap in enumerate(caps):
            chosen = min(total, cap)
            allocations[i] += chosen
            total -= chosen
    require(total == 0, 'each window budget fits the declared target power')
    return tuple(allocations)


def witness(sun, request, capacity, limit, target, start):
    have = sum(sun)
    require(0 <= min(sun) <= max(sun) <= target, 'all PV generation within target power cap')
    charge_room = tuple(min(limit, g) for g in sun)
    discharge_room = tuple(min(limit, target - g) for g in sun)
    if request <= have:
        demand = impose(request, [g - c for g, c in zip(sun, charge_room, strict=True)], charge_room)
        upper_service = request
        upper_end = start + min(capacity - start, 81 * min(have - request, sum(charge_room)) // 100)
    else:
        extra = impose(request - have, discharge_room,
                       [target - g - a for g, a in zip(sun, discharge_room, strict=True)])
        demand = tuple(g + add for g, add in zip(sun, extra, strict=True))
        delivered_stock = min(request - have, start, sum(discharge_room))
        upper_service = have + delivered_stock
        upper_end = start - delivered_stock
    served = 0
    stock = start
    for available, wanted in zip(sun, demand, strict=True):
        direct = min(available, wanted)
        charge = min(capacity - stock, 81 * min(available - direct, limit) // 100)
        discharge = min(stock, wanted - direct, limit)
        stock += charge - discharge
        served += direct + discharge
    require(sum(demand) == request and 0 <= min(demand) <= max(demand) <= target
            and (served, stock) == (upper_service, upper_end),
            'ten-second witness attains both five-minute state bounds')
    return served, stock, demand


def study(parent_plan, parent_result, pin):
    dates = days_between(parent_plan['holdout_dates'])
    source_days = [dates[0] - timedelta(days=1), *dates]
    clock = read_clock(ROOT / parent_plan['projection'], source_days)
    rows, _, _ = segments(dates, clock)
    modes = {}
    target = parent_plan['target_limit_W'] * 1000 * SCALE
    for mode, previous in parent_result['modes'].items():
        flat = previous['arms']['flat']
        limit = 0 if mode == 'zero_stock' else int(mode) * 1000 * SCALE
        capacity = 0 if mode == 'zero_stock' else int(Q(parent_plan['deliverable_capacity_Wh']) * WH)
        total = stock = 0
        cards = []
        for seg, ref in zip(rows, flat['segments'], strict=True):
            require((seg.start.isoformat(), seg.stop.isoformat(), seg.linked, len(seg.windows)) ==
                    (ref['start'], ref['stop'], ref['linked'], ref['windows']), 'same frozen chronology')
            if not seg.linked:
                stock = 0
            opening, served, request = stock, 0, 0
            trace = sha256()
            for window in seg.windows:
                wanted = sum(window.past) * SCALE
                supply = tuple(g * SCALE for g in window.target)
                delivered, stock, demand = witness(supply, wanted, capacity, limit, target, stock)
                trace.update(encoded(demand))
                request += wanted
                served += delivered
            require(Q(request, WH) == Q(ref['request_Wh']), 'same window budgets aggregated by segment')
            total += served
            cards.append({'start': ref['start'], 'opening_Wh': Q(opening, WH), 'end_Wh': Q(stock, WH),
                          'served_Wh': Q(served, WH), 'requests_sha256': trace.hexdigest()})
        delivered = Q(total, WH)
        ceiling = Q(flat['relaxation_Wh'])
        baseline = Q(flat['sums']['served_Wh'])
        require(baseline <= delivered <= ceiling, 'dominates the causal arm and respects the coarse relaxation')
        modes[mode] = {'served_Wh': delivered, 'above_flat_Wh': delivered - baseline,
                       'below_coarse_upper_Wh': ceiling - delivered, 'segments': cards}
    return {'version': 'en03/pv-window-timing-oracle/1.0.0', 'status': 'PASS', 'freeze_sha256': pin,
            'windows_per_mode': sum(len(seg.windows) for seg in rows), 'modes': modes}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('action', choices=('freeze', 'capture', 'replay'))
    p.add_argument('--freeze-sha256')
    a = p.parse_args()
    plan = load(HERE / 'protocol.json')
    parent_pin, parent_result = PARENT / 'freeze.json', PARENT / 'results/study.json'
    require(digest(parent_pin) == plan['parent_freeze_sha256']
            and digest(parent_result) == plan['parent_result_sha256'], 'bound causal comparison')
    ifile = PARENT / 'protocol.json'
    require(digest(ifile) == load(parent_pin)['files_sha256']['protocol.json'], 'same causal design')
    parent_plan = load(ifile)
    inherited = SOURCE / 'freeze.json'
    require(digest(inherited) == parent_plan['deviation']['predecessor_freeze_sha256'],
            'bound inherited units and parser')
    retained = load(inherited)['files_sha256']
    require(all(digest(SOURCE / key) == retained[key] for key in ('firm.py', 'tape.py'))
            and digest(ROOT / parent_plan['projection']) == parent_plan['projection_sha256'],
            'same timing tape and source code')
    dest, output = HERE / 'freeze.json', HERE / 'results'
    manifest = {'version': plan['version'], 'before_first_timing_witness': True,
                'files_sha256': {name: digest(HERE / name) for name in FILES}}
    if a.action == 'freeze':
        require(not output.exists(), 'freeze before calculation')
        with dest.open('xb') as f:
            f.write(encoded(manifest))
        print(digest(dest))
        return
    pin = a.freeze_sha256
    require(digest(dest) == pin and load(dest) == manifest, 'pinned ten-second witness design')
    capture = a.action == 'capture'
    if capture:
        output.mkdir()

    def retain(name, body):
        target = output / (name + '.json')
        if capture:
            with target.open('xb') as f:
                f.write(body)
        else:
            require(target.read_bytes() == body, f'exact replay {name}')

    retain('first-attempt', encoded({'freeze_sha256': pin, 'exclusive': True}))
    result = study(parent_plan, load(parent_result), pin)
    retain('study', encoded(result))
    print(json.dumps({'status': result['status'], 'study_sha256': digest(output / 'study.json')}))


if __name__ == '__main__':
    main()
