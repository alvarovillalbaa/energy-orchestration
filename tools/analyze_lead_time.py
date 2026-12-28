"""Exact full-matrix presentation; rational values and outward decimal bounds."""
import argparse
import csv
from fractions import Fraction as Q
import hashlib
import io
from pathlib import Path
import sys

OWNER=Path(__file__).resolve().parents[1];STAGE=OWNER/'successors/lead-time-v1';OUT=OWNER/'docs/results/2026/11-19'
sys.path.insert(0,str(STAGE));import record
FREEZE='54d9fd43a5ae3dc132a245bde07b02224c87ec7e2443224d356f2a9001482b0f'


def outward(value):
    if value is None:return '', ''
    scale=10**12;v=Q(value)*scale
    def decimal(n):
        a=abs(n)
        return ('-' if n<0 else '')+str(a//scale)+'.'+str(a%scale).zfill(12)
    return tuple(decimal(x) for x in (v.numerator//v.denominator,-((-v.numerator)//v.denominator)))


def analyze():
    record.checked(FREEZE)
    study=record.load(STAGE/'results/study.json');audit=record.load(STAGE/'results/audit.json')
    assert study['status']==audit['status']=='PASS' and audit['study_sha256']==record.sha(STAGE/'results/study.json')
    assert study['frontier']==record.frontier(study['rows'])
    tables={'lead-time-frontier.csv':[],'lead-time-roles.csv':[],'lead-time-battery-stocks.csv':[],'lead-time-thermal-stocks.csv':[]}
    for point in study['frontier']:
        row=dict(point)
        for key in ('expected_import_kwh','remaining_perfect_information_value_kwh','benefit_vs_hour24_kwh','next_hour_delay_penalty_kwh'):
            row[key]= '' if point[key] is None else str(point[key])
            row[key+'_lo_outward'],row[key+'_hi_outward']=outward(point[key])
        tables['lead-time-frontier.csv'].append(row)
    for role in study['rows']:
        base={k:role[k] for k in ('reveal_hour','grid_limit_kw','arm','branch','status')};w=role['witness'];h=role['reveal_hour']
        row=dict(base,import_kwh='' if w is None else str(w['imported_energy_kwh']),
            signal_battery_kwh='' if w is None else str(w['battery_energy_kwh'][4*h]),
            signal_thermal_kwh='' if w is None else w['thermal_states'][h],
            composition_battery_kwh='' if w is None else str(w['battery_energy_kwh'][96]),
            composition_thermal_kwh='' if w is None else w['thermal_states'][24])
        tables['lead-time-roles.csv'].append(row)
        if w is not None:
            for i,e in enumerate(w['battery_energy_kwh']):
                tables['lead-time-battery-stocks.csv'].append(dict(base,quarter_boundary=i,battery_kwh=str(e)))
            for i,s in enumerate(w['thermal_states']):
                tables['lead-time-thermal-stocks.csv'].append(dict(base,hour_boundary=i,thermal_kwh=s,
                    next_edge_id='' if i==48 else w['edge_ids'][i]))
    groups=[]
    for arm in record.common.ARMS:
        points=[p for p in study['frontier'] if p['grid_limit_kw']==4 and p['arm']==arm]
        groups.append({'arm':arm,'first_import_kwh':points[0]['expected_import_kwh'],'last_import_kwh':points[-1]['expected_import_kwh'],
            'total_information_value_kwh':points[-1]['remaining_perfect_information_value_kwh'],
            'positive_delay_hours':[p['reveal_hour'] for p in points[:-1] if p['next_hour_delay_penalty_kwh']>0],
            'zero_delay_hours':[p['reveal_hour'] for p in points[:-1] if p['next_hour_delay_penalty_kwh']==0],
            'last_hour_retaining_oracle_value':max(p['reveal_hour'] for p in points if p['remaining_perfect_information_value_kwh']==0)})
    payloads={}
    for name,rows in tables.items():
        stream=io.StringIO(newline='');writer=csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator='\n')
        writer.writeheader();writer.writerows(rows);payloads[name]=stream.getvalue().encode()
    analysis={'version':record.VERSION,'status':'PASS','pins':{n:record.sha(STAGE/n) for n in ('freeze.json','source-binding.json','results/study.json','results/audit.json')},
        'groups':groups,'counts':audit['counts'],'frontier_points':100,'trajectory_role_rows':200,'new_global_prefixes':23,
        'verified_quarter_transforms':sum(c['verified_quarter_transforms'] for c in audit['prefix_checks']),
        'grouped_exact_applications':sum(c['grouped_exact_applications'] for c in audit['prefix_checks']),
        'mean_terminal_checks':sum(c['checks'] for c in audit['mean_terminal_checks']),
        'compressed_scientific_bytes':study['compressed_scientific_bytes'],
        'CSV':{n:{'sha256':hashlib.sha256(raw).hexdigest(),'data_rows':len(tables[n])} for n,raw in payloads.items()},
        'old_proofs_reused_in_place':True,'physical_validation':False,'new_measurements':0,'operating_authority':'none'}
    return analysis,tables,payloads


def main(check):
    analysis,_,payloads=analyze();payloads['lead-time-analysis.json']=record.encoded(analysis)
    for name,raw in payloads.items():
        path=OUT/name
        if check:assert path.read_bytes()==raw,name
        else:
            with path.open('xb') as stream:stream.write(raw)
    print({'status':'PASS','groups':analysis['groups'],'CSV':analysis['CSV']})


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');main(p.parse_args().check)
