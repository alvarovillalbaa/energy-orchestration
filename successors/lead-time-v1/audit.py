"""Separate polygon/lattice audit and full physical witness reconstruction."""
import argparse
import hashlib
import time
from fractions import Fraction as Q
import record
import verification as v

common = record.common


def audit(settings, study_sha):
    v.independent_process()
    if record.sha(record.HERE/'results/study.json') != study_sha:
        raise ValueError('external study mismatch')
    report = record.load(record.HERE/'results/study.json')
    by, tails, cases, admission, old = record.sources(settings)
    assert report['composition_admission'] == admission and report['freeze_sha256'] == record.sha(record.HERE/'freeze.json')
    assert report['version'] == record.VERSION and report['status'] == 'PASS'
    assert report['information'] == settings['information'] and report['new_measurements'] == 0
    assert report['physical_validation'] is False and report['operating_authority'] == 'none'
    assert [(r['reveal_hour'],r['grid_limit_kw'],r['arm'],r['branch']) for r in report['rows']] == [
        (h,g,a,b) for h in record.HOURS for a in common.ARMS for b in common.BRANCHES for g in (4,2)]
    assert [r['reveal_hour'] for r in report['certificates']] == list(range(1,24))
    receipts = {r['reveal_hour']:r for r in report['certificates']}
    checker = common.module('_lead_witness_check', common.OWNER/'docs/results/2026/11-17/check_continuous_battery_feasibility_v1.py')
    tally = {'exact_bus_quarters_checked':0,'thermal_hours_checked':0,'thermal_scalar_comparisons':0,'maximum_thermal_discrepancy':0.}
    checks, means, roots = [], [], []
    total = pairs = 0; began = time.monotonic()
    for hour in record.HOURS:
        if time.monotonic()-began > settings['seconds_per_phase']:
            raise TimeoutError('audit phase cap')
        print({'reveal_hour': hour, 'phase': 'audit'}, flush=True)
        cold, warm = (record.card(old[4,b],hour) for b in common.BRANCHES)
        if hour == 0:
            # No pre-signal actions: expectation of separately certified roots.
            result = None
        elif hour == 24:
            result = old[4,'causal']
        else:
            receipt = receipts[hour]; name = 'reveal-'+str(hour).zfill(2)+'.json.xz'
            assert receipt['file'] == name
            raw, pool, data = common.storage.read(record.HERE/'results'/name)
            assert hashlib.sha256(raw).hexdigest() == receipt['compressed_sha256']
            assert hashlib.sha256(pool).hexdigest() == receipt['pool_sha256'] and record.digest(data) == receipt['canonical_sha256']
            assert len(raw) == receipt['compressed_bytes'] and data['reveal_hour'] == hour and data['grid_limit_kw'] == 4
            total += len(raw); result = common.records.restore_result(data['result'])
        if result is not None:
            terminal = record.card(result,hour)
            means.append({'reveal_hour':hour,'checks':v.verify_mean(terminal,cold,warm)})
            if hour != 24:
                checks.append({'reveal_hour':hour,**v.verify_prefix(result,by['heating-mild',4]['blocks'][:hour],terminal)})
        for arm in common.ARMS:
            pair = []; thermals = []; costs = []
            for branch in common.BRANCHES:
                row = next(r for r in report['rows'] if (r['reveal_hour'],r['grid_limit_kw'],r['arm'],r['branch']) == (hour,4,arm,branch))
                assert row['status'] == 'ATTAINED' and row['native_thermal_valid'] is True
                full = record.expand(row['witness'],cases[4,branch])
                thermal = common.inputs.inherited().predecessor().replay_thermal_path(cases[4,branch]['case'],full)
                assert thermal['valid']
                checker.witness(common.adapt(full,thermal),cases[4,branch]['case'],cases[4,branch]['base_frames'],tally)
                if arm == 'quarter_kwh_lattice':
                    assert all((e*4).denominator == 1 for e in full['battery_energy_kwh'])
                s,e = full['thermal_states'][hour],full['battery_energy_kwh'][4*hour]
                prefix = sum((q['action']['imported_kw']/4 for q in full['quarters'][:4*hour]),Q(0))
                continuation = common.scalar(old[4,branch],arm,hour,s,e)
                assert full['imported_energy_kwh'] == prefix+continuation
                assert full['imported_energy_kwh']-prefix == continuation
                # Attainment at24 independently checks carried boundary stocks.
                middle = sum((q['action']['imported_kw']/4 for q in full['quarters'][4*hour:96]),Q(0))
                state,energy = full['thermal_states'][24],full['battery_energy_kwh'][96]
                assert middle+common.scalar(tails[4,branch],arm,24,state,energy) == continuation
                costs.append(full['imported_energy_kwh']); pair.append(full);thermals.append(thermal)
                negative = next(r for r in report['rows'] if (r['reveal_hour'],r['grid_limit_kw'],r['arm'],r['branch']) == (hour,2,arm,branch))
                assert common.scalar(old[2,'heating-cold'],arm) is None
                assert negative == {'reveal_hour':hour,'grid_limit_kw':2,'arm':arm,'branch':branch,'status':'INFEASIBLE_SUPPORT',
                    'witness':None,'native_thermal_valid':None,'reason':'cold_branch_oracle_infeasible;warm_individual_feasibility_not_asserted'}
            record.same_prefix(*pair,hour)
            assert thermals[0]['trace'][:hour] == thermals[1]['trace'][:hour]
            assert common.observations(cases[4,common.BRANCHES[0]])[:hour] == common.observations(cases[4,common.BRANCHES[1]])[:hour]
            optimum = sum((common.scalar(old[4,b],arm)/2 for b in common.BRANCHES),Q(0)) if hour == 0 else common.scalar(result,arm)
            assert sum(costs,Q(0))/2 == optimum
            roots.append({'reveal_hour':hour,'arm':arm,'expected_import_kwh':optimum}); pairs += 1
    assert total == report['compressed_scientific_bytes'] <= settings['compressed_certificate_total_cap']
    assert report['frontier'] == record.frontier(report['rows'])
    v.independent_process()
    tally.pop('maximum_thermal_discrepancy')  # runtime-dependent float diagnostic is not exact replay evidence
    return {'status':'PASS','version':record.VERSION,'freeze_sha256':record.sha(record.HERE/'freeze.json'),'study_sha256':study_sha,
        'prefix_checks':checks,'mean_terminal_checks':means,'roots':roots,'counts':dict(tally,nonanticipating_pairs=pairs,
            attaining_trajectories=100,infeasible_support_role_rows=100),'new_global_prefixes':23,'reused_global_endpoints':[0,24],
        'primary_optimizer_imported':False,'source_global_proofs_recomputed':False,'formal_proof_checker':False,
        'physical_validation':False,'new_measurements':0,'operating_authority':'none'}


def main():
    p=argparse.ArgumentParser();p.add_argument('mode',choices=['capture','replay']);p.add_argument('--freeze-sha256',required=True)
    p.add_argument('--study-sha256',required=True);p.add_argument('--audit-sha256');a=p.parse_args();settings=record.checked(a.freeze_sha256)
    target=record.HERE/'results/audit.json'
    try:
        if a.mode=='replay' and record.sha(target)!=a.audit_sha256:raise ValueError('external audit mismatch')
        result=audit(settings,a.study_sha256)
        if a.mode=='capture':record.write(target,result)
        elif target.read_bytes()!=record.encoded(result):raise AssertionError('exact audit replay differs')
        print({'status':'PASS','sha256':record.sha(target)})
    except Exception as e:
        failure=record.HERE/('results/first-failure-audit-'+a.mode+'.json')
        if not failure.exists():record.write(failure,{'status':'FAIL','type':type(e).__name__,'reason':str(e),'freeze_sha256':a.freeze_sha256})
        raise


if __name__=='__main__':main()
