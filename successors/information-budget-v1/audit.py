"""Validate the envelopes from all finite reports and the retained channels."""
from fractions import Fraction as Q

import independent
import record


def risk(model,q):
    return min(a+(b-a)*q for a,b in model)


def entropy_bounds(p,law):
    h = independent.entropy(p)
    if law == [(Q(1),p)]:
        return Q(0),Q(0)
    lo = h[0]-sum(w*independent.entropy(q)[1] for w,q in law)
    hi = h[1]-sum(w*independent.entropy(q)[0] for w,q in law)
    return max(0,lo),hi


def check(row,tag,kind,p,model,offsets,tolerance):
    need = record.need
    need(row['tag'] == tag,'registered numerical role')
    fraction = Q(tag)
    law = [tuple(map(Q,a)) for a in row['law']]
    need(1<=len(law)<= (2 if kind=='price' else 4) and all(w>0 and 0<=q<=1 for w,q in law) and
         len({q for _,q in law}) == len(law),'finite positive report law')
    need(sum(w for w,_ in law)==1 and sum(w*q for w,q in law)==p,'exact Bayes plausibility')
    info = list(map(Q,row['information_nats']))
    lo,hi = entropy_bounds(p,law)
    need(0<=info[0]<=lo<=hi<=info[1],'independent mutual information enclosure')
    base = risk(model,p)
    value = sum(w*risk(model,q) for w,q in law)
    gain = base-value
    need(gain == Q(row['gross_gain_kwh']),'attaining exact channel import')
    need({a:value+(1-p)*x+p*y for a,(x,y) in offsets.items()} ==
         {a:Q(v) for a,v in row['witness_import_by_battery_kwh'].items()},'both battery cost offsets')
    lower,upper = map(Q,row['objective_optimum_interval_kwh'])
    need(0<=upper-lower<=tolerance,'registered optimum width')
    if kind=='budget':
        l,u = map(Q,row['info_budget_nats'])
        bot,top = independent.entropy(p)
        need(0<=l<=fraction*bot<=fraction*top<=u,'audit capacity value')
        if fraction==0:
            need(law==[(Q(1),p)] and info==[0,0] and gain==lower==upper==0,'zero capacity endpoint')
            return
        if fraction==1:
            need(law==[(1-p,Q(0)),(p,Q(1))] and gain==lower==upper==base,'full entropy endpoint')
            return
        need(info[1]<=l,'capacity-feasible report')
    else:
        need(row['info_budget_nats'] is None,'price role has no capacity cap')
    price,slope,dual = map(Q,(row['multiplier_kwh_per_nat'],row['dual_slope_kwh'],row['dual_cost_floor_kwh']))
    need(price>0 and (kind=='budget' or price==fraction),'valid dual price')
    need(dual<=independent.lower_bound(p,price,slope,model),'certified global dual floor')
    if row['strict_no_report_certificate']:
        need(kind=='price' and lower==upper==gain==0 and law==[(Q(1),p)] and
             independent.no_report_strict(p,price,model),'strict no-acquisition region')
    elif kind=='budget':
        need(lower==gain and upper==base-dual+price*u,'global upper at capacity')
    else:
        need(lower==gain-price*info[1] and upper==base-dual,'global price optimum bracket')


def run(result,pin,p,study_sha,proposal_sha):
    prior,model,offsets = record.sources(independent=True)
    expected = record.load(record.HERE/'results/proposals.json')
    need = record.need
    header = record.header(pin,p,prior,offsets,proposal_sha)
    need(all(record.encoded(result[k])==record.encoded(v) for k,v in header.items()),'complete model scope and sources')
    need([tuple(map(Q,pair)) for pair in result['normalized_action_losses_kwh']] == model,
         'exact reconstructed policy losses')
    tolerance = Q(p['max_optimum_enclosure_width_kwh'])
    widths = []
    inactive = prices = capacities = 0
    for row,(key,prior_value) in zip(result['roles'],record.priors(p,prior).items(),strict=True):
        need(row['prior_role']==key and Q(row['prior_cold'])==prior_value and
             Q(row['perfect_saving_kwh'])==risk(model,prior_value),'same exact prior')
        for kind,name,tags in [('price','prices',p['prices_kwh_per_nat']),('budget','entropy_budgets',p['budget_fractions_of_prior_entropy'])]:
            for value,tag in zip(row[name],tags,strict=True):
                check(value,tag,kind,prior_value,model,offsets,tolerance)
                a,b = map(Q,value['objective_optimum_interval_kwh'])
                widths.append(b-a)
                if kind=='price':
                    proposals = expected['prices'][key][tag]
                    need(Q(value['dual_slope_kwh'])==Q(proposals['dual_slope']),'bound price proposal')
                    inactive += value['strict_no_report_certificate']
                    prices += 1
                else:
                    if 0<Q(tag)<1:
                        proposals = expected['interior_budgets'][key][tag]
                        need(all(Q(value[k])==Q(proposals[v]) for k,v in
                                 [('dual_slope_kwh','dual_slope'),('multiplier_kwh_per_nat','multiplier')]),
                             'bound capacity proposal')
                    capacities += 1
    counts = {'priors':len(result['roles']),'price_roles':prices,'budget_roles':capacities,'source_cover_intervals':59,
              'distinct_action_losses':len(model),'battery_domains':len(offsets)}
    need(result['counts']==counts and max(widths)==Q(result['maximum_optimum_enclosure_width_kwh']),'complete audit')
    return {'status':'PASS','freeze_sha256':pin,'study_sha256':study_sha,'counts':counts,
            'strict_no_report_price_roles':inactive,'maximum_optimum_enclosure_width_kwh':max(widths),
            'independent_directed_series':True,'floating_proposal_imported':False,'physical_validation':False}
