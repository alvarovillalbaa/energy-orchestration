"""Audit the frozen study with sufficient independent precision."""
import argparse
import importlib.util
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
ORIGINAL = HERE.parent/'information-budget-v1'
VERSION = 'en03/information-budget/1.0.1'
ORIGINAL_FREEZE = '85750c84ae6261a73fec2c587cb1e0f6931196cbfad63134f26e3d8c09454129'
STUDY = '7ce601a085bb71ffd4d5593f3f3d840c753f1756179b05a19df9ffeb97c13584'
PROPOSALS = 'beeca294697196cc232c8962e5ed2093e5c865d59f4454522ba658876db4ad9d'
spec = importlib.util.spec_from_file_location('_information_budget_original_record',ORIGINAL/'record.py')
record = importlib.util.module_from_spec(spec)
spec.loader.exec_module(record)


def checked(pin):
    record.need(record.sha(HERE/'freeze.json')==pin,'correction freeze identity')
    freeze = record.load(HERE/'freeze.json')
    record.need(freeze['version']==VERSION and freeze['after_first_audit_refusal'] is True and
                freeze['scientific_freeze_sha256']==ORIGINAL_FREEZE,'frozen arithmetic correction')
    record.old.old.verify_files(HERE,freeze['files_sha256'])
    record.old.old.verify_files(OWNER,record.load(HERE/'source-binding.json')['original_owner_files'])
    return record.checked(ORIGINAL_FREEZE)


def audit_module():
    previous = sys.modules.get('record')
    try:
        sys.modules['record'] = record
        return record.module('_information_reused_audit',ORIGINAL/'audit.py')
    finally:
        if previous is None:
            sys.modules.pop('record')
        else:
            sys.modules['record'] = previous


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('mode',choices=('capture','replay'))
    cli.add_argument('--freeze-sha256',required=True)
    cli.add_argument('--study-sha256',required=True)
    cli.add_argument('--audit-sha256')
    a = cli.parse_args()
    protocol = checked(a.freeze_sha256)
    study = ORIGINAL/'results/study.json'
    proposed = ORIGINAL/'results/proposals.json'
    record.need(record.sha(study)==a.study_sha256==STUDY and record.sha(proposed)==PROPOSALS,
                'same previously exposed study and proposals')
    path = HERE/'results/audit.json'
    if a.mode=='capture':
        record.write(HERE/'results/first-audit-attempt.json',
                     {'freeze_sha256':a.freeze_sha256,'study_sha256':STUDY,'exclusive':True})
    else:
        record.need(record.sha(path)==a.audit_sha256,'corrected audit identity')
    record.need(not {'study','propose','directed'} & sys.modules.keys(),'no floating or primary code')
    sys.modules['record'] = record
    auditor = audit_module()
    record.need(Path(auditor.independent.__file__).resolve()==HERE/'independent.py','selected corrected arithmetic')
    study_data = record.load(study)
    result = auditor.run(study_data,ORIGINAL_FREEZE,protocol,STUDY,PROPOSALS)
    result.update({'freeze_sha256':a.freeze_sha256,'scientific_freeze_sha256':ORIGINAL_FREEZE,
                   'version':VERSION,'original_study_preserved':True,'new_proposal_generation':False})
    if a.mode=='capture':
        record.write(path,result)
    else:
        record.need(path.read_bytes()==record.encoded(result),'exact corrected audit replay')
    print(json.dumps({'status':'PASS','counts':result['counts'],'sha256':record.sha(path)},sort_keys=True))


if __name__ == '__main__':
    main()
