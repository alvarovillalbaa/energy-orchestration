"""Existing FND-01 metadata and byte integrity; no empirical validation claim."""
import argparse
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
import sys

OWNER=Path(__file__).resolve().parents[1];STAGE=OWNER/'successors/shared-prefix-dispatch-v1';OUT=OWNER/'docs/results/2026/11-18'
sys.path.insert(0,str(STAGE));import common
sys.path.insert(0,str(OWNER.parent/'research-contracts/src'))
from research_contracts import validate

FREEZE='f877a03be4481791cacfc44f086ba2250178e646e25c6a077b066ae7255134b8'

def main(check):
    common.checked(FREEZE);assert common.load(OUT/'shared-prefix-analysis.json')['status']=='PASS'
    payloads={'freeze':STAGE/'freeze.json','source-binding':STAGE/'source-binding.json','study':STAGE/'results/study.json',
              'audit':STAGE/'results/independent.json','analysis':OUT/'shared-prefix-analysis.json'}
    rejections=[]
    for name,path in payloads.items():
        target=OUT/('shared-prefix-'+name+'.artifact.json')
        if check: record=common.load(target)
        else:
            record={'schema_version':'0.1.0','artifact_id':'EN-03:shared-prefix-dispatch:1.0.0:'+name,'project_id':'EN-03',
                    'artifact_type':'SharedPrefix'+name.title().replace('-',''),'producer_version':common.VERSION,
                    'payload_path':str(path.relative_to(OWNER)),'payload_sha256':common.sha(path),'payload_schema':'en03/shared-prefix-'+name+'/1.0.0',
                    'evidence_class':'derived','units':{'energy':'kWh','power':'kW','temperature':'degC'},
                    'provenance':{'created_at':datetime.now(timezone.utc).isoformat(),'producer_revision':'sha256:'+FREEZE,
                                  'source_refs':['urn:sha256:'+common.sha(STAGE/'source-binding.json')],'parent_artifact_ids':[]},
                    'limitations':['Authored equal-weight two-branch synthetic support with24hour common prefix and deterministic reveal;not empirical probabilities or general forecast skill.',
                                   'New prefix global certificates and full composed witnesses checked;old suffix global proofs are bound accepted evidence rather than newly recomputed.',
                                   'Finite thermal graph with exact source rounded coefficients;no continuous thermal plant optimum,physical validation or operating authority.',
                                   'FND checks metadata and raw bytes only;not source authenticity,physics or scientific conclusions.',
                                   'No new measurements,untouched holdout,source-copy export,fresh installation,publication,infrastructure or recovered-laptop integration.']}
            errors=validate(record,'artifact',root=OWNER)
            if errors: raise AssertionError(errors)
            common.write(target,record)
        errors=validate(record,'artifact',root=OWNER)
        if errors: raise AssertionError(errors)
        assert record['payload_sha256']==common.sha(path) and record['producer_version']==common.VERSION
        for field,value in [('payload_sha256','0'*64),('payload_path','../escape.json'),('producer_version','main')]:
            altered=deepcopy(record);altered[field]=value;errors=validate(altered,'artifact',root=OWNER);assert errors
            rejections.append({'artifact':name,'field':field,'codes':sorted({e['code'] for e in errors})})
    result={'status':'PASS','envelopes':5,'tamper_rejections':len(rejections),'checks':rejections,
            'scope':'FND-01 schema/semantics and raw integrity only','fresh_installation':False,'physical_validation':False}
    target=OUT/'shared-prefix-fnd.json'
    if check: assert target.read_bytes()==common.encoded(result)
    else: common.write(target,result)
    print({k:result[k] for k in ('status','envelopes','tamper_rejections')})

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--check',action='store_true');main(parser.parse_args().check)
