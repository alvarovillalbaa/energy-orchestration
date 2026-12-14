"""Compare three matched threshold rules on the existing metered episodes."""

import argparse
from collections import Counter
from fractions import Fraction as Q
import json
from pathlib import Path
import sys

from policy import replay_pair

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
ORIGINAL = HERE.parent / 'metered-overnight-v1'
PARENT = HERE.parent / 'metered-overnight-v1.0.1'
sys.path.insert(0,str(ORIGINAL))
from dispatch import backwards_path
from source import admitted, digest, encoded, episodes, need
sys.path.pop(0)


def load(path):
    return json.loads(path.read_bytes())


def inputs(protocol):
    for name,expected in protocol['parent_files_sha256'].items():
        need(digest(PARENT/name)==expected,f'unchanged inherited file {name}')
    for name,expected in load(PARENT/'freeze.json')['files_sha256'].items():
        need(digest(PARENT/name)==expected,f'unchanged imported successor file {name}')
    receipt = OWNER/'docs/results/2026/11-25/metered-overnight-verification.json'
    need(digest(receipt)==protocol['parent_owner_receipt_sha256'],'accepted overnight evidence')
    design = load(PARENT/'protocol.json')
    frozen = digest(PARENT/'freeze.json')
    original = ORIGINAL/'freeze.json'
    need(digest(original)==design['previous_freeze_sha256'],'same original source and policy freeze')
    for name,expected in load(original)['files_sha256'].items():
        need(digest(ORIGINAL/name)==expected,f'unchanged original source file {name}')
    result,audit = (load(PARENT/'results'/f'{name}.json') for name in ('study','audit'))
    need(result['status']==audit['status']=='PASS' and result['counts']==audit['counts'] and
         result['freeze_sha256']==audit['freeze_sha256']==frozen,'accepted overnight result')
    return design,result,admitted(design)


def paired_metrics(pair):
    original,better = (pair[key] for key in ('original','peak_floor'))
    rows = list(zip(original['daily'],better['daily'],strict=True))
    return {'original_hits':original['hits'],'peak_floor_hits':better['hits'],
            'new_target_days':sum(b[2] and not a[2] for a,b in rows),
            'days_with_lower_peak':sum(b[0]<a[0] for a,b in rows),
            'days_with_higher_end_stock':sum(b[1]>a[1] for a,b in rows),
            'extra_peak_reduction_sum_kW':better['peak_reduction_sum_kW']-original['peak_reduction_sum_kW'],
            'original_discharge_kWh':original['discharge_output_kWh'],
            'peak_floor_discharge_kWh':better['discharge_output_kWh'],
            'original_conversion_loss_kWh':original['conversion_loss_kWh'],
            'peak_floor_conversion_loss_kWh':better['conversion_loss_kWh']}


def aggregate(rows):
    totals = {}
    for items in rows:
        for label,capacity in items['capacity'].items():
            summaries = totals.setdefault(label, {})
            for name,pair in capacity['thresholds'].items():
                summaries.setdefault(name,Counter()).update(paired_metrics(pair))
    return totals


def analyze(p, pin, design, archived, spells):
    args = [Q(design[k]) for k in ('power_kW','one_way_efficiency','target_peak_fraction','first_day_import_ceiling_kW')]
    rows = []
    for (site,spell),parent in zip(spells,archived['runs'],strict=True):
        days = [day.label for day in spell]
        need(site==parent['site'] and days==parent['days'],'same contiguous measured runs')
        capacities = {}
        for label,prior in parent['capacity'].items():
            pairs = {kind:replay_pair(spell,kind,Q(label),*args,encoded,backwards_path) for kind in p['thresholds']}
            for kind in ('self_consumption','previous_day_threshold'):
                base = pairs[kind]['original']
                need(base['hits']==prior[kind]['hits'] and base['daily']==[
                    [Q(peak),Q(stock),hit] for peak,stock,hit in prior[kind]['daily']],
                     'exact original rule parity')
            hits = prior['oracle']['hits']
            need(all(pair['peak_floor']['hits']<=hits for pair in pairs.values()),'unchanged offline upper bound')
            capacities[label] = {'oracle_hits':hits,'thresholds':pairs}
        rows.append({'site':site,'days':days,'positive_peak_days':sum(day.peak>0 for day in spell),
                     'capacity':capacities})
    counts = dict(archived['counts'])
    counts['compared_hour_pairs'] = sum(len(day.net) for _,days in spells for day in days)*len(
        design['battery_capacity_kWh'])*len(p['thresholds'])
    counts['dispatched_hours'] = 2*counts['compared_hour_pairs']
    return {'status':'PASS','version':p['version'],'freeze_sha256':pin,'counts':counts,'runs':rows,
            'pooled':aggregate(rows),'by_site':{k:aggregate([r for r in rows if r['site']==k])
             for k in sorted({x['site'] for x in rows})}}


def main():
    from battery_audit import audit

    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('mode',choices=('capture','replay','preflight'))
    cli.add_argument('--freeze-sha256')
    args = cli.parse_args()
    p = load(HERE/'protocol.json')
    design,archived,bundle = inputs(p)
    if args.mode=='preflight':
        print(json.dumps({'status':'PASS','accepted_runs':archived['counts']['runs'],'cases':p['thresholds']}))
        return
    pin, path = args.freeze_sha256,HERE/'freeze.json'
    need(digest(path)==pin,'external freeze identity')
    manifest = load(path)
    need(manifest['version']==p['version'] and manifest['before_first_calculation'],'registered comparison')
    for name,expected in manifest['files_sha256'].items():
        need(digest(HERE/name)==expected,f'unchanged frozen file {name}')
    capture,out = args.mode=='capture',HERE/'results'

    def retain(name, value):
        target, blob = out/f'{name}.json',encoded(value)
        if capture:
            with target.open('xb') as stream:
                stream.write(blob)
        else:
            need(target.read_bytes()==blob,f'identical scientific bytes {name}')

    if capture:
        out.mkdir()
        retain('first-attempt',{'exclusive':True,'freeze_sha256':pin})
    result = analyze(p,pin,design,archived,episodes(design,bundle))
    retain('study',result)
    retain('audit',audit(p,design,archived,episodes(design,bundle,independent=True),result))
    print(json.dumps({'status':'PASS','counts':result['counts'],
                      'scientific_sha256':{k:digest(out/f'{k}.json') for k in ('study','audit')}}))


if __name__=='__main__':
    main()
