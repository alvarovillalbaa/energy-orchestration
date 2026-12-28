"""Reconstruct released telemetry, guarded actions and daily outcomes."""

from collections import defaultdict
from fractions import Fraction as Q
from hashlib import sha256

from run import encoded, need


def independent_replay(days, delay, method, capacity, rate, eta, factor):
    net = [m for day in days for m in day.net]
    controlled = []
    raw_peak = defaultdict(Q)
    net_peak = defaultdict(Q)
    digest = sha256()
    stock = Q(0)
    pairs, dated = [], []
    scaled_error = []
    clipped_amounts = []
    reversals = 0
    for t,n in enumerate(net):
        disclosure = t-delay
        day = t//24
        if disclosure>=0:
            report_day = disclosure//24
            raw_peak[report_day] = max(raw_peak[report_day],net[disclosure])
            if delay:
                net_peak[report_day] = max(net_peak[report_day],controlled[disclosure])
        goal = max(factor*raw_peak[day],net_peak[day])
        if method=='local_ceiling':
            predicted = None
            demand = n
        else:
            index = t-24 if method=='previous_day_command' and t>=24 else disclosure
            need(index<=disclosure,'no future forecast observation')
            predicted = net[index] if index>=0 else Q(0)
            demand = predicted
            scaled_error.append(abs(predicted-n))
        if demand<0:
            pc,pd = min(-demand,rate,(capacity-stock)/eta),Q(0)
            c,d = max(Q(0),min(pc,-n)),Q(0)
        else:
            pc,pd = Q(0),max(Q(0),min(demand-goal,rate,stock*eta))
            c,d = Q(0),max(Q(0),min(pd,n))
        stock += c*eta-d/eta
        total = n+c-d
        need(0<=c<=pc<=rate and 0<=d<=pd<=rate and not (c and d) and
             0<=stock<=capacity and (n<=total<=0 if n<0 else 0<=total<=n),
             'guarded electrical and battery boundaries')
        if not delay:
            net_peak[day] = max(net_peak[day],total)
        controlled.append(total)
        digest.update(encoded([t,disclosure,goal,predicted,pc,pd,c,d,stock,total]))
        pairs.append((c,d))
        clipped_amounts.append(pc+pd-c-d)
        reversals += bool((pc>0 and n>=0) or (pd>0 and n<=0))
        if t%24==23:
            source_peak = max(Q(0),*net[t-23:t+1])
            need(days[day].peak==source_peak,'inherited netted daily baseline')
            observed_peak = max(Q(0),*controlled[t-23:t+1])
            dated.append([observed_peak,stock,source_peak>0 and observed_peak<=factor*source_peak])
    c,d = map(sum,zip(*pairs,strict=True))
    required = Q(0)
    for charge,discharge in reversed(pairs):
        required = max(Q(0),required+discharge/eta-charge*eta)
        need(required<=capacity,'terminal-empty charge omission certificate')
    need(required==0 and c*eta-d/eta==stock,'same whole-run conservation and empty start')
    metrics = {'charge_kWh':c,'discharge_kWh':d,'clipped_kWh':sum(clipped_amounts),
               'clipped_hours':sum(x>0 for x in clipped_amounts),'wrong_direction_hours':reversals,
               'forecast_hours':len(scaled_error),'forecast_abs_error_sum_kW':sum(scaled_error),
               'loss_kWh':c-d-stock,'peak_reduction_sum_kW':sum(day.peak-x[0] for day,x in zip(days,dated,strict=True))}
    return {'daily':dated,'hits':sum(row[2] for row in dated),'state_at_end_kWh':stock,
            'metrics':metrics,'action_tape_sha256':digest.hexdigest()}


def totals(rows, keys):
    result = {}
    for key in keys:
        cards = [r['policies'][key] for r in rows]
        daily = [x for card in cards for x in card['daily']]
        baseline = [x for row in rows for x in row['policies']['0h/local_ceiling']['daily']]
        paired = list(zip(baseline,daily,strict=True))
        metrics = {k:sum(card['metrics'][k] for card in cards) for k in cards[0]['metrics']}
        result[key] = {**metrics,'hits':sum(x[2] for x in daily),
                       'lost_vs_zero_delay':sum(a[2]>b[2] for a,b in paired),
                       'gained_vs_zero_delay':sum(a[2]<b[2] for a,b in paired),
                       'higher_peak_vs_zero_delay':sum(a[0]<b[0] for a,b in paired),
                       'lower_peak_vs_zero_delay':sum(a[0]>b[0] for a,b in paired)}
    return result


def audit(p, design, parent, spells, report):
    capacity = Q(p['capacity_kWh'])
    rate,eta,factor = (Q(design[name]) for name in ('power_kW','one_way_efficiency','target_peak_fraction'))
    keys = [str(c['delay_hours'])+'h/'+c['dispatch'] for c in p['cases']]
    slots = 0
    for (site,days),old,new in zip(spells,parent['runs'],report['runs'],strict=True):
        key = str(capacity)
        reference = old['capacity'][key]
        need(site==old['site']==new['site'] and [d.label for d in days]==old['days']==new['days'] and
             new['positive_peak_days']==sum(d.peak>0 for d in days) and new['oracle']==reference['oracle_hits'],
             'same data admission and existing maximum')
        for label,case in zip(keys,p['cases'],strict=True):
            observed = independent_replay(days,case['delay_hours'],case['dispatch'],capacity,rate,eta,factor)
            need(observed==new['policies'][label] and observed['hits']<=new['oracle'],
                 'independent causal action and outcome identity')
            slots += sum(len(d.net) for d in days)
        original = reference['thresholds']['same_day_running_threshold']['peak_floor']['daily']
        need(new['policies']['0h/local_ceiling']['daily']==[[Q(a),Q(b),c] for a,b,c in original],
             'accepted ideal current-hour outcome')
    counts = {k:v for k,v in parent['counts'].items() if k not in ('compared_hour_pairs','dispatched_hours')}
    counts.update({'policy_cases':len(keys),'dispatched_hours':slots})
    need(counts==report['counts'] and totals(report['runs'],keys)==report['pooled'],'all independently scored roles')
    for site in report['by_site']:
        subset = [r for r in report['runs'] if r['site']==site]
        need(totals(subset,keys)==report['by_site'][site],'independent per-site totals')
    return {'status':'PASS','freeze_sha256':report['freeze_sha256'],'counts':counts,
            'verified_action_slots':slots,
            'terminal_empty_charge_omission_verified':True}
