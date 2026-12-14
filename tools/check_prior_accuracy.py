"""Reopen the all-prior audit and verify portable provenance."""
import argparse
from copy import deepcopy
from datetime import datetime, timezone
from fractions import Fraction as Q
from pathlib import Path
import sys

OWNER = Path(__file__).resolve().parents[1]
STAGE = OWNER/'successors/prior-accuracy-v1'
OUT = OWNER/'docs/results/2026/11-24'
PREFIX = 'prior-accuracy-'
FREEZE = 'a2580dbebbf52d5fd763857b6e37d5d2abdb500f7859406f674c7d844fa38f1d'
sys.path[:0] = [str(STAGE),str(OWNER.parent/'research-contracts/src')]
import audit
import record
from research_contracts import validate, verify_payloads


def analysis(value,pin,proof):
    half,_ = record.sources()
    example = value['maximum_example']
    p = Q(example['cold_prior'])
    full = Q(example['spread_kwh'])
    half_spread = next(Q(r['peak_span']['spread_kwh']) for r in value['reported_priors']
                       if Q(r['peak_span']['cold_prior']) == Q(1,2))
    original = Q(half['largest_gaps']['binary_spread']['gain_gap_kwh'])
    assert half_spread == original and full > half_spread
    assert example['best_joint_masses'] == [[str(1-2*p),'0'],[str(p),str(p)]]
    return {'status':'PASS','study_sha256':pin,'largest_example':example,
            'old_half_prior_maximum_spread_kwh':half_spread,'all_prior_to_half_ratio':full/half_spread,
            'pure_warm_report_mass_at_maximum':1-2*p,'tie_report_mass_at_maximum':2*p,
            'audit_scope':{k:proof[k] for k in ('arrangement_vertices_per_battery','prior_slice_checks',
                                               'half_prior_points_checked_both_batteries')},
            'physical_validation':False}


def refused(value,pin,protocol):
    cases = [
        ('incomplete_probability_domain',lambda x:x['domain_vertices'].pop()),
        ('omitted_hinge_plane',lambda x:x['interior_lines'].pop()),
        ('invented_best_witness',lambda x:x['maximum_example']['best_joint_masses'][0].__setitem__(0,'1')),
        ('false_unique_prior',lambda x:x['maximum_example'].update(cold_prior='1/2')),
        ('changed_prior_profile_cutoff',lambda x:x.update(prior_profile_switch='1/4')),
        ('omitted_reporting_prior',lambda x:x['reported_priors'].pop()),
        ('changed_parent_role',lambda x:x.update(two_kw_positive_cold_status='FEASIBLE')),
        ('physical_promotion',lambda x:x.update(physical_validation=True)),
    ]
    result = []
    for label,modify in cases:
        altered = deepcopy(value)
        modify(altered)
        try:
            audit.check(altered,FREEZE,pin,protocol)
        except ValueError as exc:
            result.append({'case':label,'rejected':True,'reason':str(exc)})
        else:
            raise AssertionError(label)
    return result


def artifacts(protocol,created):
    parent = record.load(OUT/'forecast-channel-study.artifact.json')
    assert parent['payload_sha256'] == record.PINS['results/study.json']
    assert not validate(parent,'artifact',root=OWNER) and not verify_payloads(parent,root=OWNER)
    revision = 'sha256:'+FREEZE
    lineage = {'created_at':created,'producer_revision':revision,'parent_artifact_ids':[parent['artifact_id']],
               'source_refs':['urn:sha256:'+v for v in [*record.PINS.values(),*record.old.PINS.values()]]}

    def errors(obj):
        found = validate(obj,'artifact',root=OWNER)+verify_payloads(obj,root=OWNER)
        for k,expected in [('units',protocol['units']),('producer_version',revision),('provenance',lineage),
                           ('evidence_class','derived')]:
            if obj[k] != expected:
                found.append({'code':'prior_accuracy_'+k,'path':k})
        return found

    entries,rejections = {},[]
    for role,relative in [('freeze','freeze.json'),('study','results/study.json'),('audit','results/audit.json')]:
        path = STAGE/relative
        obj = {'schema_version':'0.1.0','artifact_id':f'EN-03:prior-accuracy:1.0.0:{role}',
               'project_id':'EN-03','artifact_type':'PriorAccuracyImportSurface','producer_version':revision,
               'payload_schema':f'en03/prior-accuracy/{role}/1.0.0','payload_path':str(path.relative_to(OWNER)),
               'payload_sha256':record.sha(path),'units':protocol['units'],'evidence_class':'derived',
               'provenance':lineage,'limitations':protocol['limits']}
        assert not errors(obj)
        entries[PREFIX+role+'.artifact.json'] = obj
        for label,changes in [('hash',{'payload_sha256':'0'*64}),('producer',{'producer_version':'main'}),
                              ('units',{'units':{**protocol['units'],'information_value':'W'}}),
                              ('source',{'provenance':{**lineage,'source_refs':lineage['source_refs'][:-1]}})]:
            found = errors({**obj,**changes})
            assert found, (role,label)
            rejections.append({'artifact':role,'case':label,'rejected':True,'structured_errors':found})
    return entries,rejections


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--check',action='store_true')
    a = cli.parse_args()
    protocol = record.checked(FREEZE)
    path = STAGE/'results/study.json'
    pin = record.sha(path)
    value = record.load(path)
    proof = audit.check(value,FREEZE,pin,protocol)
    audit_path = STAGE/'results/audit.json'
    assert audit_path.read_bytes() == record.encoded(proof)
    summary = analysis(value,pin,proof)
    receipt = PREFIX+'portable.json'
    date = record.load(OUT/receipt)['created_at'] if a.check else datetime.now(timezone.utc).isoformat()
    entries,rejections = artifacts(protocol,date)
    entries[receipt] = {'status':'PASS','created_at':date,'study_sha256':pin,'audit_sha256':record.sha(audit_path),
                        'analysis_sha256':record.digest(summary),'checks':rejections,
                        'artifact_sha256':{k:record.digest(v) for k,v in entries.items()},
                        'report_checks':refused(value,pin,protocol),'physical_validation':False}
    entries[PREFIX+'analysis.json'] = summary
    if not a.check:
        assert all(not (OUT/name).exists() for name in entries)
    for name,obj in entries.items():
        if a.check:
            assert (OUT/name).read_bytes() == record.encoded(obj),name
        else:
            record.write(OUT/name,obj)
    print('PASS: exact spread summary, three FND-01 envelopes, twelve artifact and eight report refusals')


if __name__ == '__main__':
    main()
