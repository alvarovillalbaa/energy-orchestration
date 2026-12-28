"""Derive information-budget comparisons and validate portable EN03 bindings."""
import argparse
from datetime import datetime, timezone
from fractions import Fraction as Q
import json
from pathlib import Path
import sys

OWNER = Path(__file__).resolve().parents[1]
STAGE = OWNER/'successors/information-budget-v1'
CORRECTION = OWNER/'successors/information-budget-v1.0.1'
OUT = OWNER/'docs/results/2026/11-24'
PREFIX = 'information-budget-'
PATHS = {'freeze':STAGE/'freeze.json','study':STAGE/'results/study.json',
         'audit-freeze':CORRECTION/'freeze.json','audit':CORRECTION/'results/audit.json'}
sys.path[:0] = [str(STAGE),str(OWNER.parent/'research-contracts/src')]
import record
from research_contracts import validate, verify_payloads


def verify(study,audit,p,pins):
    need = record.need
    need(study['status']==audit['status']=='PASS' and study['counts']==audit['counts'] and
         study['freeze_sha256']==audit['scientific_freeze_sha256']==pins['freeze'] and
         audit['freeze_sha256']==pins['audit-freeze'] and audit['study_sha256']==pins['study'] and
         audit['independent_directed_series'] and audit['original_study_preserved'],'accepted independent audit and lineage')
    need(study['new_dispatch_solves']==study['new_measurements']==0 and
         study['physical_validation'] is audit['physical_validation'] is False and
         study['operating_authority']=='none','synthetic scope')
    need(study['prior_pins']==record.PINS and study['units']==p['units'],'study source and units')
    roles = study['roles']
    need([r['prior_role'] for r in roles]==p['prior_roles'],'all registered priors')
    for r in roles:
        caps = r['entropy_budgets']
        need([v['tag'] for v in caps]==p['budget_fractions_of_prior_entropy'] and
             [v['tag'] for v in r['prices']]==p['prices_kwh_per_nat'],'all registered prices and budgets')
        proof = [list(map(Q,x['objective_optimum_interval_kwh'])) for x in caps]
        need(proof[0]==[0,0] and proof[-1]==[Q(r['perfect_saving_kwh'])]*2 and
             all(a[1]<b[0] for a,b in zip(proof,proof[1:])),'strict budget ranking and exact endpoints')
    need(sum(v['strict_no_report_certificate'] for r in roles for v in r['prices'])==
         audit['strict_no_report_price_roles'],'all strict no-report certificates')


def half_saving_threshold(row):
    perfect = Q(row['perfect_saving_kwh'])
    target = perfect/2
    budgets = row['entropy_budgets']
    earlier,later = next((a,b) for a,b in zip(budgets,budgets[1:])
                         if Q(a['gross_gain_kwh'])<=target<=Q(b['gross_gain_kwh']))
    mix = (target-Q(earlier['gross_gain_kwh']))/(Q(later['gross_gain_kwh'])-Q(earlier['gross_gain_kwh']))
    upper = (1-mix)*Q(earlier['information_nats'][1])+mix*Q(later['information_nats'][1])
    dual = max((target-perfect+Q(r['dual_cost_floor_kwh']))/Q(r['multiplier_kwh_per_nat'])
               for r in [*budgets,*row['prices']] if r['dual_cost_floor_kwh'] is not None)
    assert 0<dual<=upper
    return {'target_kwh':target,'information_interval_nats':[dual,upper],'time_sharing_weight':mix,
            'time_sharing_tags':[earlier['tag'],later['tag']]}


def analysis(study,audit,pins):
    arithmetic = record.module('_corrected_natural_log_interval',CORRECTION/'independent.py')
    lnlo,lnhi = arithmetic.log(Q(2))
    rows = []
    for role in study['roles']:
        need = half_saving_threshold(role)
        lo,hi = need['information_interval_nats']
        rows.append({'prior_role':role['prior_role'],'prior_cold':role['prior_cold'],
                     'half_perfect_savings_threshold':need,'threshold_interval_bits':[lo/lnhi,hi/lnlo],
                     'unpriced_perfect_saving_kwh':role['perfect_saving_kwh'],
                     'budget_rows':[{'tag':r['tag'],'optimum_gain_kwh':r['objective_optimum_interval_kwh'],
                                     'witness_reports':len(r['law'])} for r in role['entropy_budgets']],
                     'no_report_optimal_at_prices':[r['tag'] for r in role['prices'] if r['strict_no_report_certificate']]})
    return {'status':'PASS','pins':pins,'counts':study['counts'],'rows':rows,
            'strict_no_report_price_roles':audit['strict_no_report_price_roles'],
            'maximum_optimum_enclosure_width_kwh':audit['maximum_optimum_enclosure_width_kwh'],
            'physical_validation':False}


def refusals(study,audit,p,pins):
    tests = [('changed_scope',{**study,'physical_validation':True},audit,'synthetic scope'),
             ('missing_prior',{**study,'roles':study['roles'][:-1]},audit,'all registered priors'),
             ('wrong_audit',study,{**audit,'study_sha256':'0'*64},'accepted independent audit and lineage'),
             ('wrong_units',{**study,'units':{**study['units'],'information':'bit'}},audit,'study source and units')]
    for name,data,proof,message in tests:
        try:
            verify(data,proof,p,pins)
        except ValueError as e:
            assert str(e)==message,name
            yield {'case':name,'rejected':True,'reason':message}
        else:
            raise ValueError('accepted altered report '+name)


def artifacts(p,pins,date):
    parent = record.load(OUT/'prior-accuracy-study.artifact.json')
    assert parent['payload_sha256']==record.PINS['results/study.json']
    assert not validate(parent,'artifact',root=OWNER) and not verify_payloads(parent,root=OWNER)
    parents = [parent['artifact_id']]
    outputs,negatives = {},[]
    for role,path in PATHS.items():
        is_audit = role.startswith('audit')
        version = '1.0.1' if is_audit else '1.0.0'
        revision = 'sha256:'+pins['audit-freeze' if is_audit else 'freeze']
        refs = ['urn:sha256:'+h for h in [*record.PINS.values(),*([pins['freeze'],pins['study']] if is_audit else [])]]
        lineage = {'created_at':date,'producer_revision':revision,'source_refs':refs,
                   'parent_artifact_ids':parents+(['EN-03:information-budget:1.0.0:study'] if is_audit else [])}
        obj = {'schema_version':'0.1.0','artifact_id':f'EN-03:information-budget:{version}:{role}',
               'artifact_type':'FiniteForecastInformationBudget','project_id':'EN-03',
               'producer_version':revision,'payload_schema':f'en03/information-budget/{role}/{version}',
               'payload_path':str(path.relative_to(OWNER)),'payload_sha256':pins[role],'units':p['units'],
               'evidence_class':'derived','provenance':lineage,'limitations':p['limits']}

        def errors(document):
            known = validate(document,'artifact',root=OWNER)+verify_payloads(document,root=OWNER)
            for k,v in [('producer_version',revision),('units',p['units']),('provenance',lineage)]:
                if document[k]!=v:
                    known.append({'code':'information_budget_'+k,'path':k})
            return known

        assert not errors(obj)
        outputs[PREFIX+role+'.artifact.json'] = obj
        for name,change in [('payload',{'payload_sha256':'0'*64}),('revision',{'producer_version':'main'}),
                            ('units',{'units':{**p['units'],'information':'bit'}}),
                            ('source',{'provenance':{**lineage,'source_refs':refs[:-1]}})]:
            errors_found = errors({**obj,**change})
            assert errors_found,(role,name)
            negatives.append({'role':role,'case':name,'rejected':True,'structured_errors':errors_found})
    return outputs,negatives


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check',action='store_true')
    args = parser.parse_args()
    pins = {r:record.sha(path) for r,path in PATHS.items()}
    p = record.checked(pins['freeze'])
    values = [record.load(PATHS[k]) for k in ('study','audit')]
    study,audit = values
    verify(study,audit,p,pins)
    summary = analysis(study,audit,pins)
    name = PREFIX+'portable.json'
    date = record.load(OUT/name)['created_at'] if args.check else datetime.now(timezone.utc).isoformat()
    outputs,negatives = artifacts(p,pins,date)
    outputs[name] = {'status':'PASS','created_at':date,'pins':pins,'checks':negatives,
                     'report_checks':list(refusals(study,audit,p,pins)),'analysis_sha256':record.digest(summary),
                     'artifact_sha256':{k:record.digest(v) for k,v in outputs.items()},'physical_validation':False}
    outputs[PREFIX+'analysis.json'] = summary
    if not args.check:
        assert all(not (OUT/k).exists() for k in outputs)
    for k,v in outputs.items():
        if args.check:
            assert (OUT/k).read_bytes()==record.encoded(v),k
        else:
            record.write(OUT/k,v)
    print(json.dumps({'status':'PASS','envelopes':4,'artifact_refusals':len(negatives),'report_refusals':4}))


if __name__ == '__main__':
    main()
