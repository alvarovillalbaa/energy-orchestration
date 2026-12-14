"""Capture, replay and query the certified continuous alert threshold."""

import argparse
from fractions import Fraction as Q
import json

from conditional import solve, validate
from gain_bound import bounds, effective, scale_gain
from threshold_source import HERE, OWNER, admitted, delayed, first_segments, need, parents


def report(p,pin,prior,earlier,data,solved):
    alpha,beta,anchor = (Q(p['anchor'][k]) for k in ('alpha','beta','effective_sensitivity'))
    probs,_,_,optima,_,_ = solved
    need(anchor==effective(alpha,beta) and [q for _,q in probs]==list(map(Q,p['conditional_posteriors'])) and
         sum(w*q for w,q in probs)==Q(1,2),'registered likelihood and total cold prior')
    certs = first_segments(p,earlier,prior)
    rows = []
    for h,(old,segment,optimum) in enumerate(zip(prior['hours'],certs,optima,strict=True)):
        continuous,lattice = delayed.ARMS
        B = data['previous'][h,continuous,Q(0)]
        need(h==old['hour'] and B==old['baseline_continuous_kwh'] and
             old['baseline_lattice_kwh']==data['previous'][h,lattice,Q(0)],'same accepted baseline imports')
        gain = B-optimum['import_kwh']
        cap = scale_gain(old,anchor,beta)
        match = next(x for x in old['channels'] if (x['alpha'],x['beta'])==(alpha,beta))
        need(0<=gain<=cap==match['gain_kwh'],'continuous result and accepted lattice anchor bound')
        if segment is None:
            need(h==24 and not gain,'report is redundant at physical revelation')
            status = 'NO_GAIN_AT_PHYSICAL_REVEAL'
        elif gain==cap:
            need(cap>0,'interior anchor has strictly positive gain')
            status = 'EXACT_ALL_FALSE_POSITIVE_RATES'
        elif gain:
            status = 'ANCHOR_POSITIVE_THRESHOLD_GAP'
        else:
            status = 'ANCHOR_ZERO_THRESHOLD_GAP'
        rows.append({**{k:old[k] for k in ('hour','baseline_lattice_kwh','baseline_continuous_kwh','cold_only_limit_curve')},
                     'threshold_status':status,'first_segment':segment,'anchor_probabilities':[alpha,beta],
                     'observed_gain_kwh':gain,'scaled_upper_gain_kwh':cap,'anchor_optimum':optimum})
    return {'status':'PASS','version':p['version'],'freeze_sha256':pin,'hours':rows,'effective_anchor_sensitivity':anchor,
            'conditional_probabilities':probs,'root_continuous_posterior':prior['immediate_posterior_curves'][delayed.ARMS[0]],
            'counts':{'conditional_solves':len(probs),'report_hours':len(rows),
                      'exact_threshold_hours':sum(r['threshold_status']=='EXACT_ALL_FALSE_POSITIVE_RATES' for r in rows),
                      'hours_without_alert_value':sum(r['threshold_status']=='NO_GAIN_AT_PHYSICAL_REVEAL' for r in rows),
                      'positive_anchor_hours':sum(r['observed_gain_kwh']>0 for r in rows)},
            'new_measurements':0,'physical_validation':False,'operating_authority':'none'}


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
    args = parser.parse_args()
    common = delayed.lead_module().common
    path = HERE/'freeze.json'
    pin = args.freeze_sha256
    need(delayed.sha(path)==pin,'external freeze identity')
    f,p = [common.load(HERE/f'{n}.json') for n in ('freeze','protocol')]
    need(f['version']==p['version'] and f['before_first_calculation'],'same registered study')
    common.check_files(HERE,f['files_sha256'])
    out = HERE/'results'
    if args.mode=='query':
        h,a,b = args.hour,args.alpha,args.beta
        need(h is not None and 0<=h<p['hours'] and a is not None and b is not None and 0<=b<=a<=1,
             'query needs report hour and oriented probabilities in [0,1]')
        receipt = common.load(OWNER/'docs/results/2026/11-25/continuous-alert-threshold-verification.json')
        path = out/'study.json'
        need(receipt['status']=='PASS' and receipt['freeze_sha256']==pin and
             delayed.sha(path)==receipt['scientific_sha256']['study'],'certified study before querying')
        study = common.load(path)
        result = bounds(study['hours'][h],study['root_continuous_posterior'],a,b)
        print(json.dumps({'hour':h,'alpha':a,'beta':b,'gain_bounds_kwh':result,'exact':result[0]==result[1]},
                         default=str,sort_keys=True))
        return
    first = args.mode=='capture'
    if first:
        out.mkdir()
        artifact(common,out/'first-attempt.json',{'freeze_sha256':pin,'exclusive':True},True)
    settings,prior = parents(p)
    earlier,_,data = admitted(settings)
    solved = solve(data,Q(p['anchor']['alpha']),Q(p['anchor']['beta']))
    result = report(p,pin,prior,earlier,data,solved)
    artifact(common,out/'study.json',result,first)
    independent = validate(data,solved)
    for row in result['hours']:
        a,b = row['anchor_probabilities']
        lo,hi = bounds(row,result['root_continuous_posterior'],a,b)
        need(lo==hi==row['observed_gain_kwh'],'certified query reproduces independent anchor')
    audit = {'status':'PASS','freeze_sha256':pin,'counts':result['counts'],**independent,'physical_validation':False}
    artifact(common,out/'audit.json',audit,first)
    print(json.dumps({'status':'PASS','counts':result['counts'],'scientific_sha256':
                      {n:delayed.sha(out/f'{n}.json') for n in ('study','audit')}},sort_keys=True))


if __name__=='__main__':
    main()
