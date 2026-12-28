"""Capture or replay the finite-tree delayed cold-alert experiment."""

import argparse
from fractions import Fraction as Q
import json

from audit import audit
from propagate import continuous, forward, lattice, weight
from source import ARMS, HERE, checked, intake, lead_module, sha


def study(protocol, sources, pin):
    blocks,cold,silent,parent = sources
    common = lead_module().common
    value = common.bindings.module('value')
    f,_ = forward(blocks,value)
    prior = {(r['arm'],r['reveal_hour']):r['expected_import_kwh'] for r in parent if r['grid_limit_kw']==4}
    rows,summaries = [],[]
    for i,domain in enumerate(ARMS):
        baseline = prior[domain,24]
        earlier = {}
        for q in sorted(silent):
            w = weight(q)
            gains = []
            for h,states in enumerate(f):
                tails = [(1-w,silent[q][h][i]),(w,cold[h][i])]
                best = continuous(states[i],tails) if i==0 else lattice(states[i],tails,value.GRID)
                if best is None:
                    raise ValueError('no solution on registered 4 kW support')
                cost,thermal,stock = best
                gain = baseline-cost
                if gain<0 or q==0 and cost!=prior[domain,h] or h==24 and gain!=0:
                    raise ValueError('accepted perfect/no-alert boundary')
                if q==Q(1,2) and gain:
                    raise ValueError('uninformative message changes optimum')
                if gains and gain>gains[-1] or earlier and gain>earlier[h]:
                    raise ValueError('forecast timing or thinning monotonicity')
                gains.append(gain)
                shared = {'arm':domain,'reveal_hour':h,'silent_posterior_cold':q,'cold_alert_sensitivity':2*w}
                rows.append({**shared,'grid_limit_kw':4,'status':'ATTAINED','import_kwh':cost,'gain_kwh':gain,
                             'fork_thermal_stock_kwh':thermal,'fork_battery_stock_kwh':stock})
                rows.append({**shared,'grid_limit_kw':2,'status':'INFEASIBLE_COLD_SUPPORT','import_kwh':None})
            earlier = dict(enumerate(gains))
            summaries.append({'arm':domain,'silent_posterior_cold':q,'cold_alert_sensitivity':2*w,
                              'initial_gain_kwh':gains[0],'latest_full_gain_hour':max(h for h,g in earlier.items() if g==gains[0]),
                              'latest_positive_gain_hour':max((h for h,g in earlier.items() if g>0),default=None),
                              'gains_kwh':gains})
    observations = {(r['arm'],r['silent_posterior_cold'],r['reveal_hour']):r['gain_kwh']
                    for r in rows if r['grid_limit_kw']==4}
    ranges = [abs(observations[ARMS[0],q,h]-observations[ARMS[1],q,h])
              for q in silent for h in range(len(f))]
    counts = {'registered_channels':len(silent),'reveal_hours':len(f),'battery_domains':len(ARMS),
              'frontier_rows':len(rows),'attained_rows':len(rows)//2,'infeasible_support_rows':len(rows)//2}
    if counts['frontier_rows']!=protocol['expected_frontier_rows']:
        raise ValueError('delayed alert registered roles')
    return {'status':'PASS','version':protocol['version'],'freeze_sha256':pin,'counts':counts,'frontier':rows,
            'channel_summary':summaries,'prefix_layer_sha256':[common.digest(layer) for layer in f],
            'maximum_battery_domain_gain_difference_kwh':max(ranges),
            'matched_gain_pairs_equal':sum(delta==0 for delta in ranges),
            'empirical_forecast_calibration':False,'new_measurements':0,'operating_authority':'none'}


def artifact(path, data, capture):
    common = lead_module().common
    if capture:
        common.write(path,data)
    elif path.read_bytes()!=common.encoded(data):
        raise ValueError(f'changed result on replay: {path.name}')


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('mode',choices=('capture','replay'))
    p.add_argument('--freeze-sha256',required=True)
    args = p.parse_args()
    protocol = checked(args.freeze_sha256)
    capture = args.mode=='capture'
    out = HERE/'results'
    if capture:
        out.mkdir()
        artifact(out/'first-attempt.json',{'freeze_sha256':args.freeze_sha256,'preserve_on_failure':True},True)
    sources = intake(protocol)
    report = study(protocol,sources,args.freeze_sha256)
    artifact(out/'study.json',report,capture)
    correction = audit(protocol,sources,report)
    artifact(out/'audit.json',correction,capture)
    print(json.dumps({'status':'PASS','counts':report['counts'],'scientific_sha256':
                      {n:sha(out/f'{n}.json') for n in ('study','audit')}},sort_keys=True))


if __name__=='__main__':
    main()
