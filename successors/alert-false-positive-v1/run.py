"""Capture, replay or query the exact delayed likelihood calculation."""

import argparse
from fractions import Fraction as Q
import json

from false_positive_audit import check_forecast, check_prefix, check_suffix, collapsed, enforce_envelope
from false_positive_source import HERE, OWNER, admitted, delayed, hull, need, price, roots
from posterior_lattice import continuous_bounds, hour_state, planes, posterior_layers, query_lattice, root_gain


def analyze(p,pin,report,data,layers):
    root = roots(data)
    rows = []
    arm_a,arm_b = delayed.ARMS
    for h,(layer,prior) in enumerate(zip(layers,report['hours'],strict=True)):
        B = data['previous'][h,arm_b,Q(0)]
        continuum = data['previous'][h,arm_a,Q(0)]
        below,above,cutoff,perfect = planes(layer,B)
        cold,warm,edge = tuple(hull(line) for line in (below,above,cutoff))
        tau = prior['lattice_threshold']['infimum_positive_sensitivity']
        need(prior['continuous_threshold']['infimum_positive_sensitivity']==tau and
             all(v==0 for v in prior['support_jumps_kwh'].values()),'accepted both-domain cold edge and threshold')
        item = {'hour':h,'baseline_lattice_kwh':B,'baseline_continuous_kwh':continuum,
                'cold_only_limit_curve':cold,'warm_only_limit_curve':warm,'interior_threshold':edge,
                'perfect_import_kwh':perfect,'both_domain_cold_alert_threshold':tau,
                'warm_edge_false_positive_jump_kwh':price(warm,Q(0))-perfect,
                'interior_threshold_diagnostics':[(Q(b),price(edge,Q(b))) for b in p['diagnostic_beta']]}
        item['channels'] = [channel(item,layer,root[arm_a],Q(a),Q(b),'lattice',paired=True)
                            for a,b in p['diagnostic_pairs']]
        rows.append(item)
    return {'status':'PASS','version':p['version'],'freeze_sha256':pin,'hours':rows,'immediate_posterior_curves':root,
            'counts':{'report_hours':len(rows),'posterior_segments':sum(len(c) for h in layers for t in h['posterior'] for c in t),
                      'interior_threshold_segments':sum(len(r['interior_threshold']) for r in rows),
                      'warm_edge_segments':sum(len(r['warm_only_limit_curve']) for r in rows),
                      'diagnostic_channels':sum(len(r['channels']) for r in rows),
                      'prior_2kw_infeasible_roles':data['source_2kw_negatives']},
            'two_kw_support':'INFEASIBLE_FOR_ANY_BINARY_ALERT_WITH_POSITIVE_COLD_PRIOR',
            'new_measurements':0,'physical_validation':False,'operating_authority':'none'}


def channel(row,layer,root,alpha,beta,domain,*,paired=False):
    result = {'hour':row['hour'],'alpha':alpha,'beta':beta}
    if domain=='lattice':
        outcome = query_lattice(layer,alpha,beta)
        result.update(outcome)
        result['gain_kwh'] = row['baseline_lattice_kwh']-outcome['import_kwh']
    if domain=='continuous' or paired:
        gain = continuous_bounds(row,root,alpha,beta)
        result['continuous_gain_bounds_kwh'] = gain
        result['continuous_import_bounds_kwh'] = [row['baseline_continuous_kwh']-v for v in reversed(gain)]
    return result


def audit(p,source_curves,data,study,layers):
    edges = collapsed(data)
    check_prefix(data,layers,edges)
    exact_lines = check_suffix(data,layers,edges)
    hours = study['hours']
    event_checks = check_forecast(data,layers,hours,source_curves)
    root = study['immediate_posterior_curves']
    root_grid = layers[0]['posterior'][0][layers[0]['inventory_grid_kwh'].index(Q(1))]
    lattice = root[delayed.ARMS[1]]
    exact_lines += enforce_envelope(root_grid,[(m,b) for _,_,m,b in lattice])
    checks = 0
    for h,row in enumerate(hours):
        cold = row['cold_only_limit_curve']
        warm = row['warm_only_limit_curve']
        B = row['baseline_lattice_kwh']
        for probe in row['channels']:
            alpha,beta = probe['alpha'],probe['beta']
            value = probe['import_kwh']
            need(h==probe['hour'] and 0<=probe['gain_kwh']==B-value,'nonnegative gains with an ignorable report')
            upper = min(root_gain(lattice,alpha,beta), B-price(cold,(alpha-beta)/(1-beta)))
            need(probe['gain_kwh']<=upper,'independent experiment comparisons on diagnostics')
            if h==0:
                need(probe['gain_kwh']==upper==probe['continuous_gain_bounds_kwh'][0],'exact immediate value in both domains')
            if h==24:
                need(value==B and probe['continuous_gain_bounds_kwh']==[0,0],'physical split arrives before dispatch')
            if alpha==1:
                need(value==price(warm,beta),'singleton warm and mixed alarm edge')
            else:
                threshold = price(row['interior_threshold'],beta)
                need((probe['gain_kwh']>0)==(threshold is not None and alpha>threshold),'strict threshold agrees with direct values')
            checks += 1
    return {'status':'PASS','freeze_sha256':study['freeze_sha256'],'counts':study['counts'],
            'hourly_transition_groups':sum(map(len,edges)),'independent_suffix_inequalities':exact_lines,
            'independent_threshold_and_boundary_inequalities':event_checks,'direct_report_checks':checks,
            'physical_validation':False}


def artifact(common,path,data,capture):
    if capture:
        common.write(path,data)
    else:
        need(common.encoded(data)==path.read_bytes(),f'exact replay {path.name}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode',choices=('capture','replay','query'))
    parser.add_argument('--freeze-sha256',required=True)
    parser.add_argument('--hour',type=int)
    parser.add_argument('--alpha',type=Q)
    parser.add_argument('--beta',type=Q)
    parser.add_argument('--domain',choices=('lattice','continuous'),default='lattice')
    args = parser.parse_args()
    common = delayed.lead_module().common
    path = HERE/'freeze.json'
    pin = args.freeze_sha256
    need(delayed.sha(path)==pin,'externally pinned freeze')
    f,p = [common.load(HERE/f'{n}.json') for n in ('freeze','protocol')]
    need(f['version']==p['version'] and f['before_first_calculation'],'same frozen design')
    common.check_files(HERE,f['files_sha256'])
    out = HERE/'results'
    if args.mode=='query':
        h,a,b = args.hour,args.alpha,args.beta
        need(h is not None and 0<=h<p['hours'] and a is not None and b is not None and 0<=b<=a<=1,
             'query requires a report hour and oriented probabilities in [0,1]')
        receipt = common.load(OWNER/'docs/results/2026/11-25/alert-false-positive-verification.json')
        need(receipt['status']=='PASS' and receipt['freeze_sha256']==pin,'verified study before querying')
        path = out/'study.json'
        need(delayed.sha(path)==receipt['scientific_sha256']['study'],'same certified study')
        s = common.load(path)
        selected = out/f'hour-{h:02}.json'
        need(delayed.sha(selected)==s['hour_files_sha256'][h],'same certified report state')
        result = channel(s['hours'][h],common.load(selected),s['immediate_posterior_curves'][delayed.ARMS[0]],a,b,args.domain)
        print(json.dumps(result,default=str,sort_keys=True))
        return
    capture = args.mode=='capture'
    if capture:
        out.mkdir()
        artifact(common,out/'first-attempt.json',{'freeze_sha256':pin,'exclusive':True},True)
    previous,old_curves,data = admitted(p)
    layers = [hour_state(data,curves,h) for h,curves in enumerate(posterior_layers(data))]
    result = analyze(p,pin,previous,data,layers)
    digests = []
    for h,layer in enumerate(layers):
        file = out/f'hour-{h:02}.json'
        artifact(common,file,layer,capture)
        digests.append(delayed.sha(file))
    result['hour_files_sha256'] = digests
    artifact(common,out/'study.json',result,capture)
    artifact(common,out/'audit.json',audit(p,old_curves,data,result,layers),capture)
    print(json.dumps({'status':'PASS','counts':result['counts'],'scientific_sha256':
                      {n:delayed.sha(out/f'{n}.json') for n in ('study','audit')}},sort_keys=True))


if __name__=='__main__':
    main()
