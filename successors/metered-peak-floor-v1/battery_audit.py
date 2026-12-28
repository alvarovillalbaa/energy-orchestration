"""Rebuild both actions and check the matched peak and inventory ordering."""

from fractions import Fraction as Q
from hashlib import sha256
from itertools import accumulate

from run import encoded, need


def witness(kind, floor, days, cap, rate, eta, fraction, startup):
    state = Q(0)
    previous = startup
    actions, daily, trace = [], [], []
    digest = sha256()
    reduction = Q(0)
    for d in days:
        peak = Q(0)
        peaks = list(accumulate(d.net,max,initial=Q(0)))
        for h,(net,raw) in enumerate(zip(d.net,peaks[1:],strict=True)):
            level = {'self_consumption':Q(0),'previous_day_threshold':previous,
                     'same_day_running_threshold':fraction*raw}[kind]
            goal = max(level,peak) if floor else level
            before = state
            if net>=0:
                state = max(Q(0),before-min(rate,max(Q(0),net-goal))/eta)
                peak = max(peak,net-rate,net-before*eta,min(net,goal))
                c,dis = Q(0),(before-state)*eta
                need(dis<=net and dis<=rate and 0<=state<=cap,'valid standalone discharge')
            else:
                state = min(cap,before+eta*min(rate,-net))
                c,dis = (state-before)/eta,Q(0)
                need(c<=-net and c<=rate and 0<=state<=cap,'valid standalone charge')
            need(c>=0 and dis>=0 and not (c and dis),'exclusive nonnegative directions')
            actions.append((c,dis))
            digest.update(encoded([d.label,h,net,goal,c,dis,state,peak]))
            trace.append((state,peak))
        need(d.peak==peaks[-1],'independent uncontrolled peak')
        previous = fraction*peaks[-1]
        daily.append([peak,state,d.peak>0 and peak<=previous])
        reduction += d.peak-peak
    received, sent = map(sum,zip(*actions,strict=True))
    required = Q(0)
    for charged,discharged in reversed(actions):
        required = max(Q(0),required+discharged/eta-eta*charged)
        need(required<=cap,'terminal-empty charge omission certificate')
    need(required==0 and eta*received-sent/eta==state,'same zero initial state and exact conservation')
    return {'daily':daily,'hits':sum(line[2] for line in daily),
            'charge_input_kWh':received,'discharge_output_kWh':sent,'conversion_loss_kWh':received-sent-state,
            'state_at_end_before_trimming_kWh':state,'peak_reduction_sum_kW':reduction,
            'hourly_tape_sha256':digest.hexdigest()},trace


def all_metrics(runs, p, capacities):
    report = {}
    for label in capacities:
        report[label] = {}
        for kind in p['thresholds']:
            values = [r['capacity'][label]['thresholds'][kind] for r in runs]
            before = [a for item in values for a in item['original']['daily']]
            after = [b for item in values for b in item['peak_floor']['daily']]
            paired = list(zip(before,after,strict=True))
            report[label][kind] = {
                'original_hits':sum(x[2] for x in before),'peak_floor_hits':sum(x[2] for x in after),
                'new_target_days':sum(int(b[2])-int(a[2]) for a,b in paired),
                'days_with_lower_peak':sum(a[0]>b[0] for a,b in paired),
                'days_with_higher_end_stock':sum(a[1]<b[1] for a,b in paired),
                'extra_peak_reduction_sum_kW':sum(a[0]-b[0] for a,b in paired),
                'original_discharge_kWh':sum(x['original']['discharge_output_kWh'] for x in values),
                'peak_floor_discharge_kWh':sum(x['peak_floor']['discharge_output_kWh'] for x in values),
                'original_conversion_loss_kWh':sum(x['original']['conversion_loss_kWh'] for x in values),
                'peak_floor_conversion_loss_kWh':sum(x['peak_floor']['conversion_loss_kWh'] for x in values),
            }
    return report


def audit(p, design, parent, spells, result):
    rate,eta,parameter,startup = (Q(design[key]) for key in (
        'power_kW','one_way_efficiency','target_peak_fraction','first_day_import_ceiling_kW'))
    capacities = design['battery_capacity_kWh']
    compared = 0
    for (site,days),old,new in zip(spells,parent['runs'],result['runs'],strict=True):
        need(site==old['site']==new['site'] and [day.label for day in days]==old['days']==new['days'] and
             new['positive_peak_days']==sum(day.peak>0 for day in days),'independent inclusive run universe')
        for cap in capacities:
            reference = old['capacity'][cap]
            candidate = new['capacity'][cap]
            need(candidate['oracle_hits']==reference['oracle']['hits'],'same accepted perfect-foresight bound')
            for name in p['thresholds']:
                pair = candidate['thresholds'][name]
                before,old_trace = witness(name,False,days,Q(cap),rate,eta,parameter,startup)
                after,new_trace = witness(name,True,days,Q(cap),rate,eta,parameter,startup)
                need(pair=={'original':before,'peak_floor':after},'independent hourly tape and daily statistics')
                if name in ('self_consumption','previous_day_threshold'):
                    need(before['daily']==[[Q(a),Q(b),success] for a,b,success in reference[name]['daily']],
                         'same prior metered rule outcomes')
                for (s1,r1),(s2,r2) in zip(old_trace,new_trace,strict=True):
                    need(s2>=s1 and r2<=r1,'matched state and peak bound every hour')
                    compared += 1
    counts = {**parent['counts'],'compared_hour_pairs':compared,'dispatched_hours':2*compared}
    sites = sorted({site for site,_ in spells})
    need(result['counts']==counts and all_metrics(result['runs'],p,capacities)==result['pooled'] and
         {s:all_metrics([r for r in result['runs'] if r['site']==s],p,capacities) for s in sites}==result['by_site'],
         'independent counts and summary comparisons')
    return {'status':'PASS','counts':counts,'freeze_sha256':result['freeze_sha256'],
            'exact_hourly_dominance_checks':compared,'terminal_empty_charge_omission_verified':True}
