"""Score learned five-minute commitments on the frozen TalTech chronology."""

import argparse
from collections import defaultdict
from datetime import timedelta
from fractions import Fraction as Q
from hashlib import sha256
import json
from pathlib import Path
import sys

from learn import GROUPS, HORIZON, SIZE, centered, fit, requests

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
FIXED = HERE.with_name('pv-causal-window-shape-v1.0.1')
ORACLE = HERE.with_name('pv-window-timing-oracle-v1')
SOURCE = HERE.with_name('pv-causal-window-shape-v1')
FILES = ('README.md', 'protocol.json', 'learn.py', 'run.py', 'tests/test_learn.py')
sys.path.insert(0, str(SOURCE))

from firm import SCALE, WH, require
from tape import FIVE, days_between, read_clock, segments


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def load(path):
    return json.loads(path.read_bytes())


def serialized(value):
    return (json.dumps(value, default=str, sort_keys=True, separators=(',', ':')) + '\n').encode()


def bind(plan):
    for folder, key in ((FIXED, 'parent'), (ORACLE, 'oracle')):
        require(digest(folder / 'freeze.json') == plan[key + '_freeze_sha256']
                and digest(folder / 'results/study.json') == plan[key + '_result_sha256'],
                f'exact {key} evidence')
    protocol = FIXED / 'protocol.json'
    require(digest(protocol) == load(FIXED / 'freeze.json')['files_sha256']['protocol.json'],
            'exact parent design')
    parent = load(protocol)
    base_pin = SOURCE / 'freeze.json'
    require(digest(base_pin) == parent['deviation']['predecessor_freeze_sha256'], 'inherited units and decoder')
    base_files = load(base_pin)['files_sha256']
    require(all(digest(SOURCE / f) == base_files[f] for f in ('firm.py', 'tape.py'))
            and digest(ROOT / parent['projection']) == parent['projection_sha256'],
            'exact source units and projection')
    return parent, load(FIXED / 'results/study.json'), load(ORACLE / 'results/study.json')


def cohort(path, period):
    dates = days_between(period)
    rows, _, _ = segments(dates, read_clock(path, [dates[0] - timedelta(days=1), *dates]))
    return rows


def dated_windows(seg):
    for i, window in enumerate(seg.windows):
        yield (seg.start + i * FIVE).hour, window


def setups(parent):
    capacity = Q(parent['deliverable_capacity_Wh']) * WH
    require(capacity.denominator == 1 and Q(parent['round_trip_efficiency']) == Q(81, 100), 'inherited battery')
    return {'zero_stock': (0, 0),
            **{str(w): (int(capacity), w * 1000 * SCALE) for w in parent['directional_power_W']}}


def advance(tape, stock, capacity, limit, audit):
    served, potential = 0, stock
    independent_service = 0
    for gen, desired in tape:
        for power, want in zip(gen, desired, strict=True):
            surplus = max(0, power - want)
            previous = served
            served = min(previous + want, previous + power + limit, potential + power)
            potential = min(previous + want + capacity,
                            potential + min(power, want) + 81 * min(limit, surplus) // 100)
            if audit:
                direct = min(power, want)
                withdrawn = min(stock, want - direct, limit)
                stored = min(capacity - stock, 81 * (min(limit, power - direct) // 100))
                stock += stored - withdrawn
                independent_service += direct + withdrawn
                require(0 <= stock <= capacity and independent_service == served and stock + served == potential,
                        'attained independent ten-second stock witness')
    return served, potential - served


def evaluate(plan, parent, rows, model, audit_modes=None):
    arms = plan['arms']
    hardware = setups(parent)
    ledger = {k: {arm: [] for arm in arms} for k in hardware}
    states = {k: dict.fromkeys(arms, 0) for k in hardware}
    energy = clipped = 0
    deviations = dict.fromkeys(arms, 0)
    changes = dict.fromkeys(arms, 0)
    active = 0
    for seg in rows:
        tapes = {arm: [] for arm in arms}
        demand = 0
        for hour, window in dated_windows(seg):
            levels = requests(arms, window.past, hour, parent['target_limit_W'] * 1000,
                              SCALE, plan['coefficient_scale'], plan['quiet_spread_mW'], model)
            want = sum(window.past) * SCALE
            supply = tuple(v * SCALE for v in window.target)
            demand += want
            truth = centered(window.target)
            active += want > 0
            for arm, groups in levels.items():
                require(len(groups) == GROUPS and SIZE * sum(groups) == want
                        and all(level % 100 == 0 for level in groups), 'exact equal-budget shapes')
                tapes[arm].append((supply, tuple(q for level in groups for q in (level,) * SIZE)))
                changes[arm] += groups != levels['flat']
                if want:
                    deviations[arm] += sum(abs(q * HORIZON - want - y * SCALE)
                                           for q, y in zip(groups, truth, strict=True))
        energy += demand
        for mode, (capacity, limit) in hardware.items():
            for name in arms:
                opening = states[mode][name] if seg.linked else 0
                audit = audit_modes is not None and name in audit_modes[mode]
                delivered, end = advance(tapes[name], opening, capacity, limit, audit)
                states[mode][name] = end
                ledger[mode][name].append({
                    'start': seg.start.isoformat(), 'stop': seg.stop.isoformat(), 'linked': seg.linked,
                    'windows': len(seg.windows), 'request_Wh': Q(demand, WH),
                    'served_Wh': Q(delivered, WH), 'opening_Wh': Q(opening, WH), 'ending_Wh': Q(end, WH),
                })
    metrics = {arm: {'nonflat_windows': changes[arm],
                     'centered_shape_MAE_W': Q(deviations[arm], GROUPS * active * HORIZON * SCALE * 1000)}
               for arm in arms}
    return ledger, {'requested_Wh': Q(energy, WH), 'positive_requested_windows': active,
                    'windows': sum(len(seg.windows) for seg in rows),
                    'segments': len(rows), 'links': sum(seg.linked for seg in rows), 'forecast': metrics}


def sums(ledger):
    return {mode: {arm: sum(r['served_Wh'] for r in rows) for arm, rows in arms.items()}
            for mode, arms in ledger.items()}


def selection(arms, totals):
    return {mode: max(arms, key=values.__getitem__) for mode, values in totals.items()}


def summarize(ledger, parent, oracle, selected):
    result = {}
    for mode, arms in ledger.items():
        prior = parent['modes'][mode]['arms']['flat']
        available = Q(oracle['modes'][mode]['above_flat_Wh'])
        exact_limit = Q(oracle['modes'][mode]['served_Wh'])
        for new, old in zip(arms['flat'], prior['segments'], strict=True):
            require(all(new[k] == old[k] for k in ('start', 'stop', 'linked', 'windows'))
                    and all(new[k] == Q(old[k]) for k in ('served_Wh', 'request_Wh', 'opening_Wh', 'ending_Wh')),
                    'independent flat reconstruction matches every parent segment')
        by_arm = {}
        for arm, rows in arms.items():
            served = sum(r['served_Wh'] for r in rows)
            require(served <= exact_limit, 'causal arm under the exact retrospective bound')
            by_day = defaultdict(Q)
            for n, b in zip(rows, arms['flat'], strict=True):
                require(n['request_Wh'] == b['request_Wh'], 'same actual energy commitment')
                by_day[n['start'][:10]] += n['served_Wh'] - b['served_Wh']
            gain = sum(by_day.values())
            by_arm[arm] = {
                'served_Wh': served, 'gain_over_flat_Wh': gain, 'fraction_of_oracle_gain': gain / available,
                'gain_days': sum(d > 0 for d in by_day.values()), 'loss_days': sum(d < 0 for d in by_day.values()),
                'tie_days': sum(d == 0 for d in by_day.values()), 'gain_per_day_Wh': by_day, 'segments': rows,
            }
        result[mode] = {'selected': selected[mode], 'oracle_gain_Wh': available, 'arms': by_arm}
    return result


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('action', choices=('freeze', 'capture', 'replay'))
    cli.add_argument('--freeze-sha256')
    args = cli.parse_args()
    conf = load(HERE / 'protocol.json')
    parent, fixed, oracle = bind(conf)
    frozen, results = HERE / 'freeze.json', HERE / 'results'
    plan = {'version': conf['version'], 'before_first_fit': True,
            'files_sha256': {name: digest(HERE / name) for name in FILES}}
    if args.action == 'freeze':
        require(not results.exists(), 'freeze before calculating outcomes')
        with frozen.open('xb') as f:
            f.write(serialized(plan))
        print(digest(frozen))
        return
    pin = args.freeze_sha256
    require(digest(frozen) == pin and load(frozen) == plan, 'externally pinned forecast method')
    capture = args.action == 'capture'
    if capture:
        results.mkdir()

    def retain(name, value):
        target = results / f'{name}.json'
        blob = serialized(value)
        if capture:
            with target.open('xb') as handle:
                handle.write(blob)
        else:
            require(target.read_bytes() == blob, f'exact replay {name}')

    retain('first-attempt', {'freeze_sha256': pin, 'exclusive': True})
    require(conf['fit_dates'][1] == conf['selection_dates'][0]
            and conf['selection_dates'][1] == parent['holdout_dates'][0], 'ordered disjoint splits')
    raw = ROOT / parent['projection']
    fit_rows = cohort(raw, conf['fit_dates'])
    samples = [(h, w.past, w.target) for s in fit_rows for h, w in dated_windows(s)]
    model = fit(samples, conf['ridge_power_mW'], conf['coefficient_scale'])
    retain('model', {'freeze_sha256': pin, 'windows': len(samples), **model})
    tune_ledger, tune_metrics = evaluate(conf, parent, cohort(raw, conf['selection_dates']), model)
    tune_sums = sums(tune_ledger)
    selected = selection(conf['arms'], tune_sums)
    retain('selection', {'freeze_sha256': pin, 'selected': selected, 'sums_Wh': tune_sums, 'metrics': tune_metrics})
    record, metadata = evaluate(
        conf, parent, cohort(raw, parent['holdout_dates']), model,
        {k: {'flat', arm} for k, arm in selected.items()},
    )
    require(metadata['windows'] == fixed['counts']['supported_windows']
            and metadata['segments'] == fixed['counts']['calendar_segments']
            and metadata['links'] == fixed['counts']['midnight_links'], 'inherited chronology')
    report = summarize(record, fixed, oracle, selected)
    result = {'status': 'PASS', 'version': conf['version'], 'freeze_sha256': pin, 'holdout': metadata,
              'modes': report, 'audited_roles': sum(len({'flat', arm}) for arm in selected.values())}
    retain('study', result)
    print(json.dumps({'status': 'PASS', 'selection': selected, 'study_sha256': digest(results / 'study.json')}))


if __name__ == '__main__':
    main()
