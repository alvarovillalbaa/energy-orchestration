"""Exclusive capture and deterministic replay of the exact channel study."""
import argparse
import json

import record


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('mode', choices=['capture','replay'])
    cli.add_argument('phase', choices=['study','audit'])
    cli.add_argument('--freeze-sha256', required=True)
    cli.add_argument('--study-sha256')
    cli.add_argument('--audit-sha256')
    args = cli.parse_args()
    protocol = record.checked(args.freeze_sha256)
    directory = record.HERE/'results'
    target = directory/(args.phase+'.json')
    if args.phase == 'audit':
        study_path = directory/'study.json'
        record.need(record.sha(study_path)==args.study_sha256, 'external study identity')
    if args.mode == 'capture':
        record.write(directory/('first-'+args.phase+'-attempt.json'), {'freeze_sha256':args.freeze_sha256,
            'study_sha256':args.study_sha256,'preserve_on_failure':True})
    if args.phase == 'study':
        from study import run
        result = run(args.freeze_sha256,protocol)
        pin = args.study_sha256
    else:
        from audit import check
        result = check(record.load(study_path),args.freeze_sha256,args.study_sha256,protocol)
        pin = args.audit_sha256
    if args.mode == 'capture':
        record.write(target,result)
    else:
        record.need(record.sha(target)==pin and record.encoded(result)==target.read_bytes(), 'canonical replay differs')
    print(json.dumps({'status':'PASS','counts':result['counts'],'sha256':record.sha(target)},sort_keys=True))


if __name__=='__main__':
    main()
