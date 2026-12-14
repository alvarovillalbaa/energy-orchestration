"""Capture or replay precommitted equal-energy PV shapes."""

import argparse
from collections import Counter, defaultdict
from datetime import timedelta
from fractions import Fraction as Q
from hashlib import sha256
import json
from pathlib import Path
import sys

PREDECESSOR = Path(__file__).resolve().parent.with_name('pv-causal-window-shape-v1')
sys.path.insert(0, str(PREDECESSOR))

from firm import BINS, SCALE, WH, dispatch, relaxed, require
from tape import days_between, read_clock, segments


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
PARENT = HERE.with_name('pv-midnight-carry-v1')
FILES = ('README.md', 'protocol.json', 'run.py', 'tests/test_score.py')


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def load(path):
    return json.loads(path.read_bytes())


def encoded(value):
    return (json.dumps(value, sort_keys=True, indent=2, default=str) + '\n').encode()


def bindings(plan):
    prior = PREDECESSOR / 'freeze.json'
    marker = PREDECESSOR / 'results/first-attempt.json'
    deviation = plan['deviation']
    require(digest(prior) == deviation['predecessor_freeze_sha256']
            and digest(marker) == deviation['predecessor_first_attempt_sha256'],
            'preserved predecessor freeze and first attempt')
    pins = load(prior)['files_sha256']
    for name in ('firm.py', 'tape.py'):
        require(digest(PREDECESSOR / name) == pins[name], f'unchanged inherited {name}')
    for label, path in (
        ('projection', ROOT / plan['projection']),
        ('source_result', ROOT / plan['source_result']),
        ('midnight_freeze', PARENT / 'freeze.json'),
        ('midnight_result', PARENT / 'results/study.json'),
    ):
        require(digest(path) == plan[label + '_sha256'], f'immutable input {label}')
    producer = load(ROOT / plan['source_result'])
    parent = load(PARENT / 'results/study.json')
    require(producer['version'] == plan['source_version']
            and producer['source_projection_sha256'] == plan['projection_sha256']
            and parent['freeze_sha256'] == plan['midnight_freeze_sha256'], 'source and parent binding')
    return producer, parent


def config(plan):
    require(Q(plan['round_trip_efficiency']) == Q(81, 100), 'registered efficiency')
    deliverable = Q(plan['deliverable_capacity_Wh']) * WH
    require(deliverable.denominator == 1, 'exact deliverable stock ticks')
    modes = {'zero_stock': (0, 0)}
    for power in plan['directional_power_W']:
        modes[str(power)] = (int(deliverable), power * 1000 * SCALE)
    return modes


def timeline(seg):
    return {'start': seg.start.isoformat(), 'stop': seg.stop.isoformat(),
            'linked': seg.linked, 'windows': len(seg.windows)}


def score(mode, rows, arm, target_cap, upper):
    stock, previous_target = 0, None
    require(rows, 'supported segments required for scoring')
    counts = defaultdict(lambda: defaultdict(Q))
    ledger = []
    total_service = Q(0)
    for seg, (service_bound, potential_bound) in zip(rows, upper, strict=True):
        if not seg.linked:
            stock, previous_target = 0, None
        metrics, stock, previous_target = dispatch(seg.windows, arm, *mode, target_cap, stock, previous_target)
        total_service += metrics['served_Wh']
        require(total_service <= service_bound and total_service + metrics['ending_Wh'] <= potential_bound,
                'window relaxation bounds bin-level cumulative service and potential')
        day = seg.start.date().isoformat()
        for k, value in metrics.items():
            if k in ('opening_Wh', 'ending_Wh'):
                continue
            if k == 'schedule_maximum_jump_W':
                counts[day][k] = max(counts[day][k], value)
            else:
                counts[day][k] += value
        ledger.append({**timeline(seg), **metrics})
    sums = {k: sum(row[k] for row in counts.values()) for k in next(iter(counts.values()))
            if k != 'schedule_maximum_jump_W'}
    sums['schedule_maximum_jump_W'] = max(r['schedule_maximum_jump_W'] for r in counts.values())
    require(sums['served_Wh'] == total_service, 'chronological and calendar reductions agree')
    return {'sums': sums, 'segments': ledger, 'days': counts,
            'relaxation_Wh': upper[-1][0], 'relaxation_gap_Wh': upper[-1][0] - total_service}


def calibrate(plan, rows, setups):
    result = {}
    target_cap = plan['target_limit_W'] * 1000
    arms = plan['candidates']
    for name, setup in setups.items():
        upper = relaxed(rows, *setup)
        choices = {arm: score(setup, rows, arm, target_cap, upper)['sums'] for arm in arms}
        winner = max(arms, key=lambda arm: choices[arm]['served_Wh'])
        result[name] = {'selected': winner, 'metrics': choices}
    return result


def previous_baseline(rows, baseline):
    reference = baseline['segments']
    for old, now in zip(reference, rows, strict=True):
        require((old['start'], old['stop'], old['windows'], old['midnight_link']) ==
                (now['start'], now['stop'], now['windows'], now['linked']), 'same parent segment')
        target = old['arms']['mean']
        require(Q(target['carry_served_Wh']) == now['served_Wh']
                and Q(target['carry_end_Wh']) == now['ending_Wh']
                and Q(target['opening_carry_Wh']) == now['opening_Wh'],
                'flat service and inventory match each prior segment')


def contrast(report, base):
    paired = Counter()
    for day, values in report['days'].items():
        a, b = values['served_Wh'], base['days'][day]['served_Wh']
        require(values['request_Wh'] == base['days'][day]['request_Wh'], 'equal requested energy per date')
        paired['gain_days' if a > b else 'loss_days' if a < b else 'tie_days'] += 1
    return {'delivery_difference_Wh': report['sums']['served_Wh'] - base['sums']['served_Wh'],
            **{k: paired[k] for k in ('gain_days', 'loss_days', 'tie_days')}}


def heldout(plan, rows, setups, parent, selection):
    target_cap = plan['target_limit_W'] * 1000
    modes = {}
    for mode, setup in setups.items():
        upper = relaxed(rows, *setup)
        values = {arm: score(setup, rows, arm, target_cap, upper) for arm in plan['candidates']}
        flat = values['flat']
        if mode != 'zero_stock':
            previous_baseline(flat['segments'], parent['power'][mode]['points']['81/100'])
        for report in values.values():
            require(all(a['request_Wh'] == b['request_Wh'] for a, b in
                        zip(report['segments'], flat['segments'], strict=True)), 'equal requests across every segment')
            report['contrast_to_flat'] = contrast(report, flat)
        modes[mode] = {'selection': selection[mode]['selected'], 'arms': values}
    return modes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('freeze', 'capture', 'replay'))
    parser.add_argument('--freeze-sha256')
    args = parser.parse_args()
    plan = load(HERE / 'protocol.json')
    producer, old = bindings(plan)
    path = HERE / 'freeze.json'
    out = HERE / 'results'
    freeze = {'version': plan['version'], 'before_first_equal_window_comparison': True,
              'files_sha256': {name: digest(HERE / name) for name in FILES}}
    if args.action == 'freeze':
        require(not out.exists(), 'freeze before scoring')
        with path.open('xb') as handle:
            handle.write(encoded(freeze))
        print(digest(path))
        return
    pin = args.freeze_sha256
    require(digest(path) == pin and load(path) == freeze, 'externally pinned equal-window design')
    capture = args.action == 'capture'
    if capture:
        out.mkdir()

    def retain(name, result):
        dst = out / f'{name}.json'
        body = encoded(result)
        if capture:
            with dst.open('xb') as handle:
                handle.write(body)
        else:
            require(dst.read_bytes() == body, f'exact replay {name}')

    retain('first-attempt', {'freeze_sha256': pin, 'exclusive': True})
    cal_days, evaluation_days = (days_between(plan[k]) for k in ('calibration_dates', 'holdout_dates'))
    require(cal_days[-1] + timedelta(days=1) == evaluation_days[0], 'disjoint ordered date splits')
    setups = config(plan)
    source = ROOT / plan['projection']
    history_day = cal_days[0] - timedelta(days=1)
    cal, _, _ = segments(cal_days, read_clock(source, [history_day, *cal_days]))
    selected = calibrate(plan, cal, setups)
    cal_windows = sum(len(seg.windows) for seg in cal)
    retain('june-selection', {'freeze_sha256': pin, 'windows': cal_windows, 'modes': selected})

    eval_clock = read_clock(source, [cal_days[-1], *evaluation_days])
    rows, dispositions, midnight = segments(evaluation_days, eval_clock)
    require(midnight == old['admitted_midnight_dates'], 'all prior midnight admissions')
    for day, actual in dispositions.items():
        source_disposition = producer['source_dispositions'][day]
        require(source_disposition['split'] == 'holdout' and
                all(actual[k] == v for k, v in source_disposition.items() if k != 'split'),
                f'unchanged producer support on {day}')
    counts = {'calendar_segments': len(rows), 'midnight_links': sum(seg.linked for seg in rows),
              'supported_windows': sum(len(seg.windows) for seg in rows)}
    require(counts == old['counts'], 'unchanged held-out support and chronology')
    report = heldout(plan, rows, setups, old, selected)
    result = {'status': 'PASS', 'version': plan['version'], 'freeze_sha256': pin, 'counts': counts,
              'calibration_windows': cal_windows, 'evaluated_bins_per_arm': counts['supported_windows'] * BINS,
              'modes': report}
    retain('study', result)
    print(json.dumps({'status': 'PASS', 'counts': counts, 'june_selected': {
        k: v['selected'] for k, v in selected.items()}, 'study_sha256': digest(out / 'study.json')}))


if __name__ == '__main__':
    main()
