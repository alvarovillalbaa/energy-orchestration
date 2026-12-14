"""Write-once capture and separate source-bound replay/audit entry points."""
import argparse
import hashlib
import sys
import time
import common

def cards(tails, grid):
    return {b:common.tail_card(tails[grid,b]) for b in common.BRANCHES}

def capture(settings, replay=False):
    import planner
    by,tails,cases,admission = common.source_data(settings)
    results = {}; receipts = []; total = 0; began = time.monotonic()
    for grid in (4,2):
        terminal = cards(tails,grid); terminal['causal'] = planner.mean_card(terminal[common.BRANCHES[0]],terminal[common.BRANCHES[1]])
        for kind in (*common.BRANCHES,'causal'):
            if time.monotonic()-began > 900: raise TimeoutError('capture phase cap')
            print({'phase':'prefix','grid':grid,'kind':kind},flush=True)
            result = planner.solve(by['heating-mild',grid]['blocks'][:24],terminal[kind]); results[grid,kind] = result
            data = {'grid_limit_kw':grid,'kind':kind,'result':result}
            canonical,pool,raw = common.storage.compressed(data); total += len(raw)
            if total > settings['compressed_certificate_total_cap']: raise ValueError('total certificate cap')
            name = 'prefix-'+str(grid)+'-'+kind+'.json.xz'; path = common.HERE / 'results' / name
            if replay:
                _, _, old = common.storage.read(path)
                if common.records.encoded(old) != canonical: raise AssertionError('prefix exact replay differs')
                raw = path.read_bytes()
            else:
                path.parent.mkdir(parents=True,exist_ok=True)
                with path.open('xb') as stream: stream.write(raw)
            receipts.append({'grid_limit_kw':grid,'kind':kind,'file':name,'compressed_sha256':hashlib.sha256(raw).hexdigest(),
                             'pool_sha256':hashlib.sha256(pool).hexdigest(),'canonical_sha256':hashlib.sha256(canonical).hexdigest(),
                             'compressed_bytes':len(raw)})
    rows = planner.trajectories(results,by,tails,cases)
    return {'version':common.VERSION,'status':'PASS','freeze_sha256':common.sha(common.HERE/'freeze.json'),
            'composition_admission':admission,'prefix_certificates':receipts,'compressed_scientific_bytes':total,'rows':rows,
            'information':'same observations/actions/stocks for 24 hours;current forcing reveals branch at hour24;complete authored support known',
            'new_measurements':0,'physical_validation':False,'operating_authority':'none'}

def audit(settings, study_sha):
    import verification
    verification.independent_process()
    path = common.HERE/'results/study.json'
    if common.sha(path) != study_sha: raise ValueError('external study mismatch')
    report = common.load(path); by,tails,cases,admission = common.source_data(settings)
    if report['composition_admission'] != admission or report['freeze_sha256'] != common.sha(common.HERE/'freeze.json') or report['status'] != 'PASS': raise AssertionError('study binding')
    order = [(g,k) for g in (4,2) for k in (*common.BRANCHES,'causal')]
    if [(r['grid_limit_kw'],r['kind']) for r in report['prefix_certificates']] != order: raise AssertionError('certificate order')
    results = {}; checks = []; means = []; total = 0; began = time.monotonic()
    for receipt in report['prefix_certificates']:
        if time.monotonic()-began > 900: raise TimeoutError('audit phase cap')
        grid,kind = receipt['grid_limit_kw'],receipt['kind']; print({'phase':'audit','grid':grid,'kind':kind},flush=True)
        if receipt['file'] != 'prefix-'+str(grid)+'-'+kind+'.json.xz': raise ValueError('unregistered certificate locator')
        raw,pool,data = common.storage.read(common.HERE/'results'/receipt['file']); total += len(raw)
        if len(raw) != receipt['compressed_bytes'] or hashlib.sha256(raw).hexdigest() != receipt['compressed_sha256'] or hashlib.sha256(pool).hexdigest() != receipt['pool_sha256'] or common.digest(data) != receipt['canonical_sha256']: raise AssertionError('payload binding')
        if (data['grid_limit_kw'],data['kind']) != (grid,kind): raise AssertionError('payload identity')
        result = common.records.restore_result(data['result']); terminal = cards(tails,grid)
        if kind == 'causal':
            card = (result['layers'][-1],result['lattice'][-1]); means.append(verification.verify_mean(card,terminal[common.BRANCHES[0]],terminal[common.BRANCHES[1]]))
        else: card = terminal[kind]
        checks.append(verification.verify_prefix(result,by['heating-mild',grid]['blocks'][:24],card)); results[grid,kind] = result
    if total != report['compressed_scientific_bytes'] or total > settings['compressed_certificate_total_cap']: raise AssertionError('byte accounting')
    outcomes,tally = verification.inspect_tree(report['rows'],results,cases,tails)
    verification.independent_process()
    return {'version':common.VERSION,'status':'PASS','freeze_sha256':common.sha(common.HERE/'freeze.json'),'study_sha256':study_sha,
            'prefix_checks':checks,'mean_terminal_checks':means,'outcomes':outcomes,'counts':tally,
            'source_tail_certificates_reverified_globally':False,'source_tail_audit':'continuous-import-optimum-v1.0.4/results/audit.json',
            'new_prefix_certificates_verified_globally':True,'complete_composed_thermal_paths_recomputed':True,
            'imports_primary_optimizer':False,'new_measurements':0,'physical_validation':False,'operating_authority':'none'}

def main():
    parser = argparse.ArgumentParser(); parser.add_argument('mode',choices=('main','replay','audit','audit-replay'))
    parser.add_argument('--freeze-sha256',required=True); parser.add_argument('--study-sha256'); parser.add_argument('--audit-sha256')
    args = parser.parse_args(); settings = common.checked(args.freeze_sha256)
    try:
        if args.mode in ('main','replay'):
            if args.mode == 'replay' and common.sha(common.HERE/'results/study.json') != args.study_sha256: raise ValueError('external study mismatch')
            result = capture(settings,args.mode == 'replay'); target = common.HERE/'results/study.json'
        else:
            result = audit(settings,args.study_sha256); target = common.HERE/'results/independent.json'
        if args.mode in ('main','audit'): common.write(target,result)
        else:
            if args.mode == 'audit-replay' and common.sha(target) != args.audit_sha256: raise ValueError('external audit mismatch')
            if target.read_bytes() != common.encoded(result): raise AssertionError('exact phase replay differs')
        print({'mode':args.mode,'status':'PASS','sha256':common.sha(target)})
    except Exception as exc:
        target = common.HERE/'results'/('first-failure-'+args.mode+'.json')
        if not target.exists(): common.write(target,{'status':'FAIL','mode':args.mode,'type':type(exc).__name__,'reason':str(exc),'freeze_sha256':args.freeze_sha256})
        raise

if __name__ == '__main__': main()
