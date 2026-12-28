"""Capture the first exact phase or replay its bytes against pinned evidence."""
import argparse
import json

import record


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('mode',choices=('capture','replay'))
    cli.add_argument('phase',choices=('study','audit'))
    cli.add_argument('--freeze-sha256',required=True)
    cli.add_argument('--study-sha256')
    cli.add_argument('--audit-sha256')
    a = cli.parse_args()
    protocol = record.checked(a.freeze_sha256)
    directory = record.HERE/'results'
    path = directory/(a.phase+'.json')
    study_path = directory/'study.json'
    if a.mode == 'replay' or a.phase == 'audit':
        record.need(record.sha(study_path) == a.study_sha256,'external study identity')
    if a.mode == 'capture':
        record.write(directory/('first-'+a.phase+'-attempt.json'),
                     {'freeze_sha256':a.freeze_sha256,'study_sha256':a.study_sha256,'exclusive':True})
    if a.phase == 'study':
        from study import execute
        result,expected = execute(a.freeze_sha256,protocol),a.study_sha256
    else:
        from audit import check
        result = check(record.load(study_path),a.freeze_sha256,a.study_sha256,protocol)
        expected = a.audit_sha256
    if a.mode == 'capture':
        record.write(path,result)
    else:
        record.need(record.sha(path) == expected and path.read_bytes() == record.encoded(result),'exact phase replay')
    print(json.dumps({'status':'PASS','counts':result['counts'],'sha256':record.sha(path)},sort_keys=True))


if __name__ == '__main__':
    main()
