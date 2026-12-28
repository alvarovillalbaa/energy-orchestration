"""Certify each proposed experiment using one global dual slope."""
from fractions import Fraction as Q
from itertools import product

import directed
import record


def risk(model,q):
    return min(a*(1-q)+b*q for a,b in model)


def compact(reports):
    masses = {}
    for w,q in reports:
        if w:
            masses[q] = masses.get(q,0)+w
    return [(w,q) for q,w in sorted(masses.items())]


def pair(p,values):
    lo,hi = map(Q,values)
    record.need(0<=lo<=p<=hi<=1,'posterior pair contains prior')
    if lo == hi:
        return [(Q(1),p)]
    return compact([((hi-p)/(hi-lo),lo),((p-lo)/(hi-lo),hi)])


def gain(model,p,law):
    return risk(model,p)-sum(w*risk(model,q) for w,q in law)


def mix(law,other,weight):
    return compact([(w*(1-weight),q) for w,q in law]+[(w*weight,q) for w,q in other])


def capacity_law(model,p,target,proposals):
    laws = [pair(p,r) for r in proposals]+[[(Q(1),p)]]
    available = [(directed.information(p,v)[1],v) for v in laws]
    candidates = []
    for (x,a),(y,b) in product(available,repeat=2):
        if x<=target:
            fraction = min(Q(1),(target-x)/(y-x)) if y>x else Q(1)
            candidates.append(mix(a,b,fraction))
    return max(candidates,key=lambda law:gain(model,p,law))


def section(p,tag,kind,proposal,model,offsets):
    base = risk(model,p)
    fraction = Q(tag)
    multiplier = dual = slope = None
    budget = None
    if kind == 'price':
        multiplier = fraction
        slope = Q(proposal['dual_slope'])
        reports = pair(p,proposal['pair'])
    else:
        budget = directed.bounds(tuple(fraction*x for x in directed.entropy(p)))
        if fraction == 0:
            reports = [(Q(1),p)]
        elif fraction == 1:
            reports = [(1-p,Q(0)),(p,Q(1))]
        else:
            multiplier,slope = Q(proposal['multiplier']),Q(proposal['dual_slope'])
            reports = capacity_law(model,p,budget[0]-Q(1,10**22),proposal['pairs'])
    saving = gain(model,p,reports)
    info = directed.bounds(directed.information(p,reports))
    if kind == 'budget':
        record.need(fraction==1 or info[1]<=budget[0],'certified information cap')
    if multiplier is not None:
        floor = directed.dual_floor(p,multiplier,slope,model)
        dual = directed.bounds((floor,floor))[0]
        lo = saving-multiplier*info[1] if kind=='price' else saving
        hi = base-dual+(multiplier*budget[1] if budget else 0)
    else:
        lo = hi = saving
    inactive = kind=='price' and reports==[(Q(1),p)] and directed.no_report_strict(p,multiplier,model)
    if inactive:
        lo = hi = Q(0)
    return {'tag':tag,'law':reports,'information_nats':info,'gross_gain_kwh':saving,
            'objective_optimum_interval_kwh':[lo,hi],'info_budget_nats':budget,'strict_no_report_certificate':inactive,
            'dual_cost_floor_kwh':dual,'multiplier_kwh_per_nat':multiplier,'dual_slope_kwh':slope,
            'witness_import_by_battery_kwh':{a:base+(1-p)*l+p*r-saving for a,(l,r) in offsets.items()}}


def run(pin,protocol,prior,model,offsets,proposals,h):
    roles = []
    widths = []
    for key,p in record.priors(protocol,prior).items():
        prices = [section(p,s,'price',proposals['prices'][key][s],model,offsets) for s in protocol['prices_kwh_per_nat']]
        budgets = [section(p,s,'budget',proposals['interior_budgets'][key].get(s),model,offsets)
                   for s in protocol['budget_fractions_of_prior_entropy']]
        for row in prices+budgets:
            lo,hi = row['objective_optimum_interval_kwh']
            width = hi-lo
            record.need(0<=width<=Q(protocol['max_optimum_enclosure_width_kwh']),
                        f'global optimum tolerance at {key}, {row["tag"]}: {float(width)}')
            widths.append(width)
        roles.append({'prior_role':key,'prior_cold':p,'prices':prices,'entropy_budgets':budgets,
                      'perfect_saving_kwh':risk(model,p)})
    counts = {'priors':len(roles),'price_roles':sum(len(r['prices']) for r in roles),
              'budget_roles':sum(len(r['entropy_budgets']) for r in roles),'source_cover_intervals':59,'distinct_action_losses':len(model),
              'battery_domains':len(offsets)}
    return {**record.header(pin,protocol,prior,offsets,h),'counts':counts,'normalized_action_losses_kwh':model,
            'roles':roles,'maximum_optimum_enclosure_width_kwh':max(widths)}
