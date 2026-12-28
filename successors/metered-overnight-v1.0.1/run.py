"""Run the frozen model with its documented first-day rule threshold."""

import argparse
from fractions import Fraction as Q
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
PARENT = HERE.parent/'metered-overnight-v1'
sys.path.insert(0, str(PARENT))
from overnight_audit import audit
from run import admitted, analyze, digest, encoded, episodes, need
from source import Day
sys.path.pop(0)


def protocol():
    p = json.loads((HERE/'protocol.json').read_bytes())
    old_freeze = PARENT/'freeze.json'
    need(digest(old_freeze) == p['previous_freeze_sha256'], 'exact original freeze')
    for name, sha in json.loads(old_freeze.read_bytes())['files_sha256'].items():
        need(digest(PARENT/name) == sha, f'unchanged original {name}')
    old = json.loads((PARENT/'protocol.json').read_bytes())
    need('first_day_import_ceiling_kW' not in old and '1 kW threshold' in old['rule_information'] and
         p['first_day_import_ceiling_kW'] == '1', 'unchanged registered initial rule threshold')
    old['version'] = p['version']
    need(old == {k:v for k,v in p.items() if k not in ('first_day_import_ceiling_kW','previous_freeze_sha256')},
         'only the executable threshold and version changed')
    return p


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode',choices=('capture','replay','preflight'))
    parser.add_argument('--freeze-sha256')
    args = parser.parse_args()
    p = protocol()
    if args.mode == 'preflight':
        authored = [Day('2016-01-01',(Q(-1),Q(0)),Q(0),Q(0)),
                    Day('2016-01-02',(Q(1),Q(0)),Q(1),None)]
        result = analyze(p,'authored_preflight',[('T2',authored)],
                         {'counts':{'day_roles':2,'complete_days':2}})
        card = result['pooled'][p['primary_capacity_kWh']]
        need(card['daily_empty'] == 0 and card['oracle'] == 1, 'authored configuration replay')
        print(json.dumps({'status':'PASS','first_day_import_ceiling_kW':p['first_day_import_ceiling_kW'],
                          'authored_configuration_checked':True}))
        return
    frozen, pin = HERE/'freeze.json', args.freeze_sha256
    need(digest(frozen) == pin, 'externally pinned design')
    freeze = json.loads(frozen.read_bytes())
    need(freeze['version'] == p['version'] and freeze['before_first_calculation'], 'registered corrected version')
    for name, sha in freeze['files_sha256'].items():
        need(digest(HERE/name) == sha, f'unchanged correction {name}')
    capture, out = args.mode == 'capture', HERE/'results'

    def retain(name,value):
        path, body = out/f'{name}.json', encoded(value)
        if capture:
            with path.open('xb') as stream:
                stream.write(body)
        else:
            need(path.read_bytes() == body, f'exact replay {name}')

    if capture:
        out.mkdir()
        retain('first-attempt', {'freeze_sha256':pin,'exclusive':True})
    bundle = admitted(p)
    result = analyze(p,pin,episodes(p,bundle),bundle[1])
    retain('study',result)
    retain('audit',audit(p,bundle,result))
    print(json.dumps({'status':'PASS','counts':result['counts'],
                      'scientific_sha256':{name:digest(out/f'{name}.json') for name in ('study','audit')}}))


if __name__ == '__main__':
    main()
