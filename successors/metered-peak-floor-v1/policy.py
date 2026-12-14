"""Replay fixed and adaptive thresholds with a daily peak floor."""

from collections import Counter
from fractions import Fraction as Q
from hashlib import sha256


def step(net, stock, peak, target, capacity, rate, eta):
    if net<0:
        charge = min(-net,rate,(capacity-stock)/eta)
        return stock+eta*charge,peak,charge,Q(0)
    discharge = min(rate,eta*stock,max(Q(0),net-target))
    return stock-discharge/eta,max(peak,net-discharge),Q(0),discharge


def threshold(kind, previous, raw_peak, target_fraction):
    if kind=='self_consumption':
        return Q(0)
    if kind=='previous_day_threshold':
        return previous
    if kind=='same_day_running_threshold':
        return target_fraction*raw_peak
    raise ValueError('registered threshold rule')


def replay_pair(spell, kind, cap, power, eta, fraction, startup, encoded, trim):
    arms = ('original','peak_floor')
    stock = dict.fromkeys(arms,Q(0))
    receipts = {arm:sha256() for arm in arms}
    charge_total, discharge_total = Counter(),Counter()
    charge_path = {arm:[] for arm in arms}
    discharge_path = {arm:[] for arm in arms}
    scores = {arm:[] for arm in arms}
    previous = startup
    for day in spell:
        peak = dict.fromkeys(arms,Q(0))
        uncontrolled = Q(0)
        for h,net in enumerate(day.net):
            uncontrolled = max(uncontrolled,net)
            ordinary = threshold(kind,previous,uncontrolled,fraction)
            for arm in arms:
                target = max(ordinary,peak[arm]) if arm=='peak_floor' else ordinary
                x,c,charge,discharge = step(net,stock[arm],peak[arm],target,cap,power,eta)
                stock[arm],peak[arm] = x,c
                charge_total[arm] += charge
                discharge_total[arm] += discharge
                charge_path[arm].append(charge*eta)
                discharge_path[arm].append(discharge/eta)
                receipts[arm].update(encoded([day.label,h,net,target,charge,discharge,x,c]))
            if stock['peak_floor']<stock['original'] or peak['peak_floor']>peak['original']:
                raise ValueError('matched stock and peak dominance')
        if uncontrolled!=day.peak:
            raise ValueError('unchanged uncontrolled daily peak')
        previous = fraction*uncontrolled
        for arm in arms:
            scores[arm].append([peak[arm],stock[arm],uncontrolled>0 and peak[arm]<=previous])
    result = {}
    for arm in arms:
        trim(charge_path[arm],discharge_path[arm],cap)
        charged,discharged = charge_total[arm],discharge_total[arm]
        result[arm] = {'daily':scores[arm],'hits':sum(row[2] for row in scores[arm]),
                       'charge_input_kWh':charged,'discharge_output_kWh':discharged,
                       'conversion_loss_kWh':(1-eta)*charged+(1/eta-1)*discharged,
                       'state_at_end_before_trimming_kWh':stock[arm],
                       'peak_reduction_sum_kW':sum(day.peak-row[0] for day,row in zip(spell,scores[arm],strict=True)),
                       'hourly_tape_sha256':receipts[arm].hexdigest()}
    return result
