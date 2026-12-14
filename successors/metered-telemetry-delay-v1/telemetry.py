"""Separate delayed requests from idealized same-hour local limits."""

from collections import Counter
from fractions import Fraction as Q
from hashlib import sha256


def request(estimate, ceiling, stock, capacity, rate, eta):
    charge = min(rate,(capacity-stock)/eta,max(Q(0),-estimate))
    discharge = min(rate,eta*stock,max(Q(0),estimate-ceiling))
    return charge,discharge


def clip(charge, discharge, actual):
    return min(charge,max(Q(0),-actual)),min(discharge,max(Q(0),actual))


def available(net, controlled, t, d, fraction, method, day_start):
    newest = t-d
    end = max(day_start,newest+1)
    seen_raw = max([Q(0),*net[day_start:end]])
    seen_controlled = max([Q(0),*controlled[day_start:min(t,end)]])
    ceiling = max(fraction*seen_raw,seen_controlled)
    if method=='local_ceiling':
        return ceiling,None,newest
    if method=='previous_day_command' and 0<=t-24<=newest:
        return ceiling,net[t-24],newest
    return ceiling,net[newest] if newest>=0 else Q(0),newest


def replay(spell, case, capacity, rate, eta, fraction, encoded, certify_trim):
    net = tuple(x for day in spell for x in day.net)
    controlled = []
    digest = sha256()
    stock = Q(0)
    metrics = Counter(dict.fromkeys(('charge_kWh','discharge_kWh','clipped_kWh','clipped_hours',
                                     'wrong_direction_hours','forecast_hours','forecast_abs_error_sum_kW'),0))
    supplied, withdrawn, daily = [], [], []
    d,method = case['delay_hours'],case['dispatch']
    for day_index,day in enumerate(spell):
        if len(day.net)!=24:
            raise ValueError('one complete UTC day')
        first = day_index*24
        for j,actual in enumerate(day.net):
            t = first+j
            target,guess,last = available(net,controlled,t,d,fraction,method,first)
            proposed = request(actual if guess is None else guess,target,stock,capacity,rate,eta)
            charge,discharge = clip(*proposed,actual)
            clipped = sum(proposed)-charge-discharge
            stock += charge*eta-discharge/eta
            adjusted = actual+charge-discharge
            if not 0<=stock<=capacity or charge*discharge:
                raise ValueError('exclusive actions preserve inventory')
            controlled.append(adjusted)
            supplied.append(charge*eta)
            withdrawn.append(discharge/eta)
            metrics['charge_kWh'] += charge
            metrics['discharge_kWh'] += discharge
            metrics['clipped_kWh'] += clipped
            metrics['clipped_hours'] += clipped>0
            metrics['wrong_direction_hours'] += bool((proposed[0] and actual>=0) or (proposed[1] and actual<=0))
            if guess is not None:
                metrics['forecast_hours'] += 1
                metrics['forecast_abs_error_sum_kW'] += abs(guess-actual)
            digest.update(encoded([t,last,target,guess,*proposed,charge,discharge,stock,adjusted]))
        peak = max(Q(0),*controlled[first:first+24])
        daily.append([peak,stock,day.peak>0 and peak<=fraction*day.peak])
    certify_trim(supplied,withdrawn,capacity)
    metrics['loss_kWh'] = (1-eta)*metrics['charge_kWh'] + (1/eta-1)*metrics['discharge_kWh']
    metrics['peak_reduction_sum_kW'] = sum(day.peak-row[0] for day,row in zip(spell,daily,strict=True))
    return {'daily':daily,'hits':sum(d[2] for d in daily),'state_at_end_kWh':stock,
            'metrics':dict(metrics),'action_tape_sha256':digest.hexdigest()}
