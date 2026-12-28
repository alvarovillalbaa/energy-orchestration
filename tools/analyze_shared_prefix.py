"""Exact raw-to-table readback for the authored two-branch comparison."""
import argparse
import csv
from fractions import Fraction as Q
import hashlib
import io
from pathlib import Path
import sys

OWNER=Path(__file__).resolve().parents[1];STAGE=OWNER/'successors/shared-prefix-dispatch-v1';OUT=OWNER/'docs/results/2026/11-18'
sys.path.insert(0,str(STAGE));import common
FREEZE='f877a03be4481791cacfc44f086ba2250178e646e25c6a077b066ae7255134b8'

def analyze():
    common.checked(FREEZE);study=common.load(STAGE/'results/study.json');audit=common.load(STAGE/'results/independent.json')
    assert study['status']==audit['status']=='PASS' and audit['study_sha256']==common.sha(STAGE/'results/study.json')
    summary=[];trajectories=[]
    for row in audit['outcomes']:
        data={k:row[k] for k in ('grid_limit_kw','arm','status','causal_expected_import_kwh','oracle_expected_import_kwh','perfect_information_value_kwh')}
        for k in ('causal_expected_import_kwh','oracle_expected_import_kwh','perfect_information_value_kwh'):
            data[k+'_rounded6']=None if row[k] is None else format(float(row[k]),'.6f')
        summary.append(data)
    for row in study['rows']:
        witness=row['witness'];data={k:row[k] for k in ('grid_limit_kw','arm','policy','branch','status')}
        data.update({'import_kwh':None if witness is None else witness['imported_energy_kwh'],
                     'fork_battery_kwh':None if witness is None else witness['battery_energy_kwh'][96],
                     'fork_thermal_kwh':None if witness is None else witness['thermal_states'][24]})
        trajectories.append(data)
    payloads={}
    for name,rows in [('shared-prefix-summary.csv',summary),('shared-prefix-trajectories.csv',trajectories)]:
        stream=io.StringIO(newline='');writer=csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator='\n');writer.writeheader();writer.writerows(rows)
        payloads[name]=stream.getvalue().encode()
    result={'version':common.VERSION,'status':'PASS','pins':{n:common.sha(STAGE/n) for n in ('freeze.json','source-binding.json','results/study.json','results/independent.json')},
            'summary':summary,'counts':audit['counts'],'prefix_certificates':len(study['prefix_certificates']),
            'verified_prefix_quarter_transforms':sum(r['verified_quarter_transforms'] for r in audit['prefix_checks']),
            'grouped_exact_prefix_applications':sum(r['grouped_exact_applications'] for r in audit['prefix_checks']),
            'mean_terminal_checks':sum(audit['mean_terminal_checks']),
            'compressed_scientific_bytes':study['compressed_scientific_bytes'],
            'CSV':{n:{'sha256':hashlib.sha256(raw).hexdigest(),'data_rows':len(summary) if 'summary' in n else len(trajectories)} for n,raw in payloads.items()},
            'decimal_columns_are_rounded_presentation_only':True,'authored_branch_weights_exact':['1/2','1/2'],
            'new_measurements':0,'source_tails_globally_recomputed':False,'physical_validation':False,'operating_authority':'none'}
    return result,summary,trajectories,payloads

def main(check):
    result,_,_,payloads=analyze();payloads['shared-prefix-analysis.json']=common.encoded(result)
    for name,raw in payloads.items():
        path=OUT/name
        if check: assert path.read_bytes()==raw,name
        else:
            with path.open('xb') as stream: stream.write(raw)
    print({'status':'PASS','summary_rows':4,'trajectory_rows':16,'counts':result['counts']})

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--check',action='store_true');main(parser.parse_args().check)
