"""Write-once signal-time matrix, retaining all negative support roles."""
import argparse
import hashlib
import time
import record
import planner

common = record.common


def capture(settings, replay):
    by, tails, cases, admission, old = record.sources(settings)
    rows, receipts = [], []
    total = 0
    began = time.monotonic()
    for hour in record.HOURS:
        if time.monotonic()-began > settings['seconds_per_phase']:
            raise TimeoutError('phase cap')
        print({'reveal_hour': hour, 'phase': 'primary'}, flush=True)
        terminal = planner.mean_card(*(record.card(old[4,b], hour) for b in common.BRANCHES))
        result = old[4,'causal'] if hour == 24 else planner.solve(by['heating-mild',4]['blocks'][:hour], terminal)
        if hour == 24 and record.card(result,24) != terminal:
            raise AssertionError('endpoint terminal differs')
        if 0 < hour < 24:
            data = {'reveal_hour': hour, 'grid_limit_kw': 4, 'result': result}
            canonical, pool, raw = common.storage.compressed(data)
            total += len(raw)
            if total > settings['compressed_certificate_total_cap']:
                raise ValueError('certificate cap')
            name = 'reveal-'+str(hour).zfill(2)+'.json.xz'
            path = record.HERE / 'results' / name
            if replay:
                old_raw, old_pool, old_data = common.storage.read(path)
                if common.records.encoded(old_data) != canonical:
                    raise AssertionError('prefix exact replay differs')
                raw = old_raw
            else:
                path.parent.mkdir(parents=True, exist_ok=True)
                with path.open('xb') as stream:
                    stream.write(raw)
            receipts.append({'reveal_hour': hour, 'file': name, 'compressed_sha256': hashlib.sha256(raw).hexdigest(),
                'pool_sha256': hashlib.sha256(pool).hexdigest(), 'canonical_sha256': hashlib.sha256(canonical).hexdigest(),
                'compressed_bytes': len(raw)})
        for arm in common.ARMS:
            prefix = planner.walk(result, by['heating-mild',4]['blocks'], arm, 0, hour)
            for branch in common.BRANCHES:
                middle = planner.walk(old[4,branch], by['heating-mild',4]['blocks'], arm, hour, 24,
                                      prefix['battery_energy_kwh'][-1], prefix['thermal_states'][-1])
                merged = planner.join(prefix, middle)
                tail = planner.walk(tails[4,branch], cases[4,branch]['blocks'], arm, 24, 48,
                                    merged['battery_energy_kwh'][-1], merged['thermal_states'][-1])
                full = planner.join(merged, tail)
                thermal = common.inputs.inherited().predecessor().replay_thermal_path(cases[4,branch]['case'], full)
                if not thermal['valid']:
                    raise AssertionError('native thermal replay')
                rows.append({'reveal_hour': hour, 'grid_limit_kw': 4, 'arm': arm, 'branch': branch,
                             'status': 'ATTAINED', 'witness': record.compact(full), 'native_thermal_valid': True})
                if common.scalar(old[2,'heating-cold'],arm) is not None:
                    raise AssertionError('source cold negative changed')
                rows.append({'reveal_hour': hour, 'grid_limit_kw': 2, 'arm': arm, 'branch': branch,
                    'status': 'INFEASIBLE_SUPPORT', 'witness': None, 'native_thermal_valid': None,
                    'reason': 'cold_branch_oracle_infeasible;warm_individual_feasibility_not_asserted'})
    return {'version': record.VERSION, 'status': 'PASS', 'freeze_sha256': record.sha(record.HERE/'freeze.json'),
        'composition_admission': admission, 'certificates': receipts, 'compressed_scientific_bytes': total,
        'rows': rows, 'frontier': record.frontier(rows), 'new_measurements': 0, 'physical_validation': False,
        'operating_authority': 'none', 'information': settings['information']}


def main():
    p = argparse.ArgumentParser(); p.add_argument('mode', choices=['capture','replay'])
    p.add_argument('--freeze-sha256', required=True); p.add_argument('--study-sha256')
    a = p.parse_args(); settings = record.checked(a.freeze_sha256)
    target = record.HERE/'results/study.json'
    try:
        if a.mode == 'replay' and record.sha(target) != a.study_sha256:
            raise ValueError('external study mismatch')
        report = capture(settings, a.mode == 'replay')
        if a.mode == 'capture':
            record.write(target, report)
        elif target.read_bytes() != record.encoded(report):
            raise AssertionError('exact study replay differs')
        print({'status': 'PASS', 'sha256': record.sha(target)})
    except Exception as e:
        failure = record.HERE/('results/first-failure-study-'+a.mode+'.json')
        if not failure.exists():
            record.write(failure, {'status':'FAIL','type':type(e).__name__,'reason':str(e),'freeze_sha256':a.freeze_sha256})
        raise


if __name__ == '__main__':
    main()
