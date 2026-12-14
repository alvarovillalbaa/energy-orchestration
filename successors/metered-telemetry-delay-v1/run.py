"""Compare metered battery dispatch under supervisory reporting delays."""

import argparse
from collections import Counter
from fractions import Fraction as Q
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import sys

from telemetry import replay

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.parent/'metered-peak-floor-v1'
REFERENCE = '0h/local_ceiling'


def need(condition, message):
    if not condition:
        raise ValueError(message)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def load(path):
    return json.loads(path.read_bytes())


def encoded(value):
    return (json.dumps(value,default=str,sort_keys=True,separators=(',',':'))+'\n').encode()


def bind(p):
    for name,expected in p['parent_files_sha256'].items():
        need(digest(PARENT/name)==expected,f'unchanged previous result {name}')
    for name,expected in load(PARENT/'freeze.json')['files_sha256'].items():
        need(digest(PARENT/name)==expected,f'unchanged frozen parent file {name}')
    receipt = OWNER/'docs/results/2026/11-25/metered-peak-floor-verification.json'
    need(digest(receipt)==p['parent_owner_receipt_sha256'],'accepted parent evidence')
    report,audit = [load(PARENT/'results'/f'{key}.json') for key in ('study','audit')]
    need(report['status']==audit['status']=='PASS' and report['counts']==audit['counts'] and
         report['freeze_sha256']==audit['freeze_sha256']==digest(PARENT/'freeze.json'),'same accepted experiment')
    sys.path.insert(0,str(PARENT))
    spec = importlib.util.spec_from_file_location('peak_floor_parent',PARENT/'run.py')
    inherited = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(inherited)
    sys.path.pop(0)
    design,_,bundle = inherited.inputs(load(PARENT/'protocol.json'))
    need(design['primary_capacity_kWh']==p['capacity_kWh'],'same battery as previous primary comparison')
    return design,report,inherited,bundle


def case_id(case):
    return f"{case['delay_hours']}h/{case['dispatch']}"


def summarize(rows, case_ids):
    outcomes = {}
    for label in case_ids:
        out = Counter()
        for case in rows:
            candidate = case['policies'][label]
            base = case['policies'][REFERENCE]
            matched = list(zip(base['daily'],candidate['daily'],strict=True))
            out.update(candidate['metrics'])
            out['hits'] += candidate['hits']
            out['lost_vs_zero_delay'] += sum(a[2] and not b[2] for a,b in matched)
            out['gained_vs_zero_delay'] += sum(b[2] and not a[2] for a,b in matched)
            out['higher_peak_vs_zero_delay'] += sum(b[0]>a[0] for a,b in matched)
            out['lower_peak_vs_zero_delay'] += sum(b[0]<a[0] for a,b in matched)
        outcomes[label] = dict(out)
    return outcomes


def analyze(p, pin, design, parent, inherited, spells):
    spec = tuple(Q(design[k]) for k in ('power_kW','one_way_efficiency','target_peak_fraction'))
    cap = Q(p['capacity_kWh'])
    keys = [case_id(c) for c in p['cases']]
    rows = []
    for (site,days),old in zip(spells,parent['runs'],strict=True):
        labels = [d.label for d in days]
        need(site==old['site'] and labels==old['days'],'same measured episodes')
        reference = old['capacity'][str(cap)]
        policy = reference['thresholds']['same_day_running_threshold']['peak_floor']
        outputs = {k:replay(days,c,cap,*spec,encoded,inherited.backwards_path)
                   for c,k in zip(p['cases'],keys,strict=True)}
        baseline = outputs[REFERENCE]
        need(baseline['hits']==policy['hits'] and
             baseline['daily']==[[Q(a),Q(b),c] for a,b,c in policy['daily']] and
             baseline['state_at_end_kWh']==Q(policy['state_at_end_before_trimming_kWh']),
             'exact zero-delay previous study parity')
        need(all(result['hits']<=reference['oracle_hits'] for result in outputs.values()),
             'same perfect-foresight upper bound')
        rows.append({'site':site,'days':labels,'positive_peak_days':sum(d.peak>0 for d in days),
                     'oracle':reference['oracle_hits'],'policies':outputs})
    counts = {k:v for k,v in parent['counts'].items() if k not in ('compared_hour_pairs','dispatched_hours')}
    counts.update({'policy_cases':len(keys),'dispatched_hours':sum(len(d.net) for _,days in spells for d in days)*len(keys)})
    return {'status':'PASS','version':p['version'],'freeze_sha256':pin,'counts':counts,'runs':rows,
            'pooled':summarize(rows,keys),'by_site':{s:summarize([r for r in rows if r['site']==s],keys)
             for s in sorted({r['site'] for r in rows})}}


def main():
    from local_audit import audit

    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('mode',choices=('capture','replay','preflight'))
    cli.add_argument('--freeze-sha256')
    args = cli.parse_args()
    p = load(HERE/'protocol.json')
    design,previous,inherited,bundle = bind(p)
    if args.mode=='preflight':
        print(json.dumps({'status':'PASS','preserved_days':previous['counts']['complete_days'],'cases':len(p['cases'])}))
        return
    freeze,pin = HERE/'freeze.json',args.freeze_sha256
    need(digest(freeze)==pin,'external freeze pin')
    manifest = load(freeze)
    need(manifest['version']==p['version'] and manifest['before_first_calculation'],'registered comparison')
    for name,expected in manifest['files_sha256'].items():
        need(digest(HERE/name)==expected,f'unchanged frozen file {name}')
    capture,out = args.mode=='capture',HERE/'results'

    def retain(name,value):
        dest,blob = out/f'{name}.json',encoded(value)
        if capture:
            with dest.open('xb') as stream:
                stream.write(blob)
        else:
            need(dest.read_bytes()==blob,f'byte-identical {name}')

    if capture:
        out.mkdir()
        retain('first-attempt',{'exclusive':True,'freeze_sha256':pin})
    result = analyze(p,pin,design,previous,inherited,inherited.episodes(design,bundle))
    retain('study',result)
    retain('audit',audit(p,design,previous,inherited.episodes(design,bundle,independent=True),result))
    print(json.dumps({'status':'PASS','counts':result['counts'],
                      'scientific_sha256':{k:digest(out/f'{k}.json') for k in ('study','audit')}}))


if __name__=='__main__':
    main()
