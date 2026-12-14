"""Exact finite sensitivity curves and certified continuous comparisons."""

import argparse
from collections import Counter
from fractions import Fraction as Q
import json

from check_frontier import audit
from continuous import continuous_cover, threshold_certificate
from lattice import lattice_curves, price, threshold
from sensitivity_inputs import HERE, delayed, input_data, need


def check_source_curves(data,curves):
    for (h,domain,alpha),v in data['previous'].items():
        if domain==delayed.ARMS[1] and alpha<1:
            need(price(curves[h],alpha)==v,'matches all original non-perfect lattice values')


def study(p,data,pin,curves):
    continuous,lattice = delayed.ARMS
    dense = data['previous']
    baseline = dense[0,lattice,Q(0)]
    points,queries,coverage,offset = continuous_cover(p,data,curves,baseline)
    rows = []
    for h,(curve,cover) in enumerate(zip(curves,coverage,strict=True)):
        old = dense[h,lattice,Q(0)]
        perfect = dense[h,lattice,Q(1)]
        ct = dense[h,continuous,Q(1)]
        lt = price(curve,Q(1))
        need(lt>=perfect and points[h][Q(1)]>=ct,'perfect-information support relaxation')
        need(all(price(curve,seg[0])>=perfect for seg in curve),'nonnegative sensitivity gain bound')
        for s in range(h):
            knots = {Q(0),Q(1),*(seg[0] for seg in curve),*(seg[0] for seg in curves[s])}
            need(all(price(curves[s],x)<=price(curve,x) for x in knots),'all-sensitivity latency monotonicity')
        th = threshold(curve,old,perfect)
        rows.append({'hour':h,'lattice_cost_curve':curve,'continuous_cover':cover,'baseline_import_kwh':old,
                     'lattice_threshold':th,'continuous_threshold':threshold_certificate(points[h],
                         dense[h,continuous,Q(0)],ct,th,curve,cover),
                     'support_jumps_kwh':{'lattice':lt-perfect,'continuous':points[h][Q(1)]-ct},
                     'perfect_alert_imports_kwh':{'lattice':perfect,'continuous':ct}})
    counts = {'hours':len(rows),'lattice_affine_intervals':sum(len(r['lattice_cost_curve']) for r in rows),
              'continuous_interval_dispositions':dict(Counter(seg['status'] for r in rows for seg in r['continuous_cover'])),
              'continuous_threshold_dispositions':dict(Counter(r['continuous_threshold']['status'] for r in rows)),
              'new_continuous_probes':len(queries),'sampled_source_values_reopened':len(dense),
              'prior_2kw_infeasible_roles':data['source_2kw_negatives']}
    return {'status':'PASS','freeze_sha256':pin,'version':p['version'],'counts':counts,'hours':rows,
            'lattice_minus_continuous_baseline_kwh':offset,'new_continuous_probes':queries,
            'two_kw_support':'INFEASIBLE_AT_ALL_SENSITIVITIES','physical_validation':False,'operating_authority':'none'}


def artifact(common,path,result,capture):
    if capture:
        common.write(path,result)
    else:
        need(path.read_bytes()==common.encoded(result),'exact replay '+path.name)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('mode',choices=('capture','replay'))
    cli.add_argument('--freeze-sha256',required=True)
    args = cli.parse_args()
    common = delayed.lead_module().common
    path = HERE/'freeze.json'
    need(delayed.sha(path)==args.freeze_sha256,'external freeze')
    f = common.load(path)
    common.check_files(HERE,f['files_sha256'])
    p = common.load(HERE/'protocol.json')
    need(f['version']==p['version'] and f['source_files_sha256']==p['source_files_sha256']
         and f['before_first_complete_matrix'],'registered study design')
    out = HERE/'results'
    capture = args.mode=='capture'
    if capture:
        out.mkdir()
        artifact(common,out/'first-attempt.json',{'freeze_sha256':args.freeze_sha256,'exclusive':True},True)
    data = input_data(p)
    curves = lattice_curves(data)
    check_source_curves(data,curves)
    artifact(common,out/'lattice.json',{'freeze_sha256':args.freeze_sha256,'curves':curves},capture)
    result = study(p,data,args.freeze_sha256,curves)
    artifact(common,out/'study.json',result,capture)
    check = audit(p,data,result)
    artifact(common,out/'audit.json',check,capture)
    print(json.dumps({'status':'PASS','counts':result['counts'],'scientific_sha256':
                     {n:delayed.sha(out/f'{n}.json') for n in ('study','audit')}},sort_keys=True))


if __name__=='__main__':
    main()
