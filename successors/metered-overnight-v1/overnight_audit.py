"""Independent minimum-stock optimization and direct flow checks."""

from collections import Counter
from fractions import Fraction as Q
from itertools import pairwise

from source import episodes, need


def before_day(day, next_stock, cap, power, eta, factor, attained):
    required = next_stock
    peak = factor*day.peak
    for rate in reversed(day.net):
        if rate < 0:
            required = max(Q(0), required-eta*min(power,-rate))
        elif attained and rate > peak:
            need_this_hour = rate-peak
            if need_this_hour > power:
                return None
            required += need_this_hour/eta
            if required > cap:
                return None
    return required


def lower_stock_optimum(days, cap, power, eta, factor, protected):
    future = {0: Q(0)}
    work = 0
    for day in reversed(days):
        starts = {}
        candidates = ([True] if day.label in protected else
                      [False, True] if day.peak > 0 else [False])
        for count, stock in future.items():
            for hit in candidates:
                starting = before_day(day, stock, cap, power, eta, factor, hit)
                work += 1
                if starting is not None:
                    key = count+hit
                    if key not in starts or starting < starts[key]:
                        starts[key] = starting
        future = starts
    return max(k for k,v in future.items() if v == 0), work


def check_witness(days, report, cap, power, eta, factor, protected):
    states = iter(pairwise(report['states_kWh']))
    path = report['states_kWh']
    need(len(path) == 1+sum(len(d.net) for d in days) and
         path[0] == path[-1] == 0 and min(path) >= 0 and max(path) <= cap, 'complete empty-end state witness')
    scores = []
    for day, chosen in zip(days, report['chosen_days'], strict=True):
        peak = Q(0)
        for net in day.net:
            start, stop = next(states)
            if net < 0:
                need(0 <= (stop-start)/eta <= min(power,-net), 'charge respects surplus and power')
            else:
                discharge = eta*(start-stop)
                need(0 <= discharge <= min(net,power), 'discharge respects import and power')
                peak = max(peak, net-discharge)
        seen = day.peak > 0 and peak <= factor*day.peak
        need(chosen == seen and (day.label not in protected or seen), 'matched threshold witness')
        scores.append(seen)
    need(sum(scores) == report['hits'], 'witness objective')


def verify_rule(days, report, cap, power, eta, factor, initial, full_use):
    stored = Q(0)
    uses = []
    prev = None
    hit_count = 0
    for day, kept in zip(days, report['daily'], strict=True):
        predicted = initial if prev is None else factor*prev
        prior_peak = max(Q(0), *day.net)
        peak = Q(0)
        for net in day.net:
            charge = min(cap-stored,eta*min(power,max(Q(0),-net)))
            reduction = (min(power, max(Q(0), net if full_use else net-predicted), stored*eta)
                         if net >= 0 else Q(0))
            peak = max(peak,net-reduction)
            uses.append((charge,reduction/eta))
            stored += charge-reduction/eta
        is_hit = prior_peak != 0 and peak <= factor*prior_peak
        need(kept == [peak,stored,is_hit], 'direct rule power, energy and outcome replay')
        hit_count += is_hit
        prev = prior_peak
    need(report['hits'] == hit_count and report['state_at_end_before_trimming_kWh'] == stored,
         'same raw causal rule scores and terminal energy')
    target_stock = Q(0)
    for charge, withdrawal in reversed(uses):
        target_stock = max(Q(0),target_stock+withdrawal-charge)
        need(target_stock <= cap, 'trimming preserves real withdrawals')
    need(target_stock == 0, 'terminal normalization leaves import unchanged')


def audit(p, bundle, study):
    raw = episodes(p,bundle,independent=True)
    power, eta, factor, initial = (Q(p[name]) for name in
                                   ('power_kW','one_way_efficiency','target_peak_fraction','first_day_import_ceiling_kW'))
    pooled = {label:Counter() for label in p['battery_capacity_kWh']}
    sites = {site:{label:Counter() for label in pooled} for site,_ in raw}
    n_optima = paths = attempts = positive = 0
    for (site, days), stored in zip(raw,study['runs'],strict=True):
        positives = sum(d.peak > 0 for d in days)
        positive += positives
        need((site,[day.label for day in days],positives) ==
             (stored['site'],stored['days'],stored['positive_peak_days']), 'same admitted contiguous runs')
        need(stored['capacity'].keys() == pooled.keys(), 'all capacity roles')
        for label,cards in stored['capacity'].items():
            cap = Q(label)
            protected = [d.label for d in days if d.peak > 0 and
                         before_day(d,Q(0),cap,power,eta,factor,True) == 0]
            need(protected == cards['daily_empty'], 'independent one-day feasibility')
            for key,guard in (('oracle',set()),('oracle_preserve',set(protected))):
                value, work = lower_stock_optimum(days,cap,power,eta,factor,guard)
                need(value == cards[key]['hits'], 'independent whole-run optimum')
                check_witness(days,cards[key],cap,power,eta,factor,guard)
                attempts += work
                paths += 1
                n_optima += 1
            for key,full_use in (('self_consumption',True),('previous_day_threshold',False)):
                verify_rule(days,cards[key],cap,power,eta,factor,initial,full_use)
                need(cards[key]['hits'] <= cards['oracle']['hits'], 'comparable offline bound')
            for total in (pooled[label],sites[site][label]):
                total['daily_empty'] += len(protected)
                for key in ('oracle','oracle_preserve','self_consumption','previous_day_threshold'):
                    total[key] += cards[key]['hits']
    known = bundle[1]['counts']
    counts = {'site_days': known['day_roles'], 'complete_days': sum(len(d) for _,d in raw),
              'unavailable_days': known['day_roles']-known['complete_days'], 'positive_peak_days': positive,
              'runs': len(raw), 'longest_run_days': max(len(d) for _,d in raw)}
    need(counts == study['counts'] and pooled == study['pooled'] and sites == study['by_site'],
         'exact cohort, pooled and household outcomes')
    return {'status': 'PASS', 'freeze_sha256': study['freeze_sha256'], 'counts': counts,
            'optimal_counts_certified': n_optima, 'complete_witnesses_reopened': paths,
            'independent_day_transition_attempts': attempts}
