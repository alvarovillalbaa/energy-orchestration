"""Capture numerical proposals once and reproduce both proof phases."""
import argparse
import json
import sys

import record


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('mode',choices=('capture','replay'))
    cli.add_argument('phase',choices=('study','audit'))
    cli.add_argument('--freeze-sha256',required=True)
    cli.add_argument('--study-sha256')
    cli.add_argument('--audit-sha256')
    a = cli.parse_args()
    p = record.checked(a.freeze_sha256)
    directory = record.HERE/'results'
    path = directory/(a.phase+'.json')
    study_path = directory/'study.json'
    proposed = directory/'proposals.json'
    first = a.mode == 'capture'
    if a.phase == 'audit' or not first:
        record.need(record.sha(study_path)==a.study_sha256,'explicit study identity')
        record.need(record.sha(proposed)==record.load(study_path)['proposals_sha256'],'retained proposal identity')
    if a.phase == 'audit' and not first:
        record.need(record.sha(path)==a.audit_sha256,'explicit audit identity')
    if first:
        record.write(directory/('first-'+a.phase+'-attempt.json'),
                     {'freeze_sha256':a.freeze_sha256,'study_sha256':a.study_sha256,'exclusive':True})
    if a.phase == 'study':
        import study
        prior,model,offsets = record.sources()
        if first:
            import propose
            record.write(proposed,propose.run(p,prior,model))
        result = study.run(a.freeze_sha256,p,prior,model,offsets,record.load(proposed),record.sha(proposed))
    else:
        record.need(not {'study','propose','directed'} & sys.modules.keys(),'no primary or floating imports')
        import audit
        result = audit.run(record.load(study_path),a.freeze_sha256,p,a.study_sha256,record.sha(proposed))
    if first:
        record.write(path,result)
    else:
        record.need(path.read_bytes()==record.encoded(result),'exact phase replay')
    print(json.dumps({'status':'PASS','counts':result['counts'],'sha256':record.sha(path)},sort_keys=True))


if __name__ == '__main__':
    main()
