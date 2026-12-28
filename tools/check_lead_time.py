"""Bound whole-report integrity refusals; the separate audit owns global proof."""
import argparse
from copy import deepcopy
from pathlib import Path
import sys

OWNER=Path(__file__).resolve().parents[1];STAGE=OWNER/'successors/lead-time-v1';OUT=OWNER/'docs/results/2026/11-19'
sys.path.insert(0,str(STAGE));import record
FREEZE='54d9fd43a5ae3dc132a245bde07b02224c87ec7e2443224d356f2a9001482b0f'


def validate(report,audit):
    errors=[]
    def need(ok,code):
        if not ok:errors.append({'code':code})
    need(record.digest(report)==record.digest(record.load(STAGE/'results/study.json')),'AUDITED_REPORT_INTEGRITY')
    need(audit['study_sha256']==record.sha(STAGE/'results/study.json'),'AUDIT_BINDING')
    need(report.get('freeze_sha256')==FREEZE,'FREEZE_BINDING')
    need(report.get('physical_validation') is False and report.get('operating_authority')=='none','EVIDENCE_BOUNDARY')
    need(report.get('new_measurements')==0,'NO_NEW_MEASUREMENTS')
    need(len(report.get('rows',[]))==200,'COMPLETE_ROLE_MATRIX')
    need(len(report.get('frontier',[]))==100,'COMPLETE_FRONTIER')
    need([r['reveal_hour'] for r in report['certificates']]==list(range(1,24)),'COMPLETE_CERTIFICATES')
    try:need(report['frontier']==record.frontier(report['rows']),'FRONTIER_RECONSTRUCTION')
    except (AssertionError,TypeError,KeyError):errors.append({'code':'FRONTIER_RECONSTRUCTION'})
    return errors


def main(check):
    record.checked(FREEZE);report=record.load(STAGE/'results/study.json');audit=record.load(STAGE/'results/audit.json')
    assert not validate(report,audit)
    mutations=[('freeze',lambda x:x.update(freeze_sha256='0'*64)),
        ('physical',lambda x:x.update(physical_validation=True)),('actuation',lambda x:x.update(operating_authority='enabled')),
        ('measurements',lambda x:x.update(new_measurements=1)),('missing_role',lambda x:x['rows'].pop()),
        ('missing_frontier',lambda x:x['frontier'].pop()),('missing_certificate',lambda x:x['certificates'].pop()),
        ('wrong_signal',lambda x:x['rows'][0].update(reveal_hour=25)),
        ('cold_support_promotion',lambda x:x['rows'][1].update(status='ATTAINED')),
        ('battery_reset',lambda x:x['rows'][0]['witness']['battery_energy_kwh'].__setitem__(96,record.Q(0))),
        ('false_import',lambda x:x['rows'][0]['witness'].update(imported_energy_kwh=record.Q(0))),
        ('false_frontier',lambda x:x['frontier'][0].update(expected_import_kwh=record.Q(0)))]
    checks=[]
    for name,mutate in mutations:
        altered=deepcopy(report);mutate(altered);errors=validate(altered,audit);assert errors,name
        checks.append({'mutation':name,'rejected':True,'structured_errors':errors})
    result={'status':'PASS','complete_report_integrity_mutations_refused':12,'checks':checks,
        'checker_sha256':record.sha(Path(__file__)),'study_sha256':record.sha(STAGE/'results/study.json'),
        'scope':'Audited byte/semantic binding;does not independently repeat global proof for forged reports.'}
    path=OUT/'lead-time-negative-reports.json'
    if check:assert path.read_bytes()==record.encoded(result)
    else:record.write(path,result)
    print({'status':'PASS','integrity_refusals':12})


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');main(p.parse_args().check)
