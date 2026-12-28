"""Verify source intersection and every forecast-stage optimum using other enumerations."""

from fractions import Fraction as Q

from propagate import forward
from source import ARMS, HERE, lead_module


def require(condition,message):
    if not condition:
        raise ValueError(message)


def endpoints(prefix, reports, domain, polygon):
    found = []
    kernel = polygon.inherited
    for thermal, current in enumerate(prefix):
        if domain==ARMS[0]:
            funds = [current]+[card[thermal] for _,card in reports]
            weights = [Q(1)]+[w for w,_ in reports]
            queries = {x for pieces in funds for lo,hi,_,_ in pieces for x in (lo,hi)}
            for x in queries:
                costs = [kernel.point_value(f,x) for f in funds]
                if all(v is not None for v in costs):
                    found.append((sum(w*v for w,v in zip(weights,costs,strict=True)),thermal,x))
        else:
            for k,cost in enumerate(current):
                if cost is None:
                    continue
                suitable = [card[thermal][k] for _,card in reports]
                if None not in suitable:
                    total = cost+sum(w*v for (w,_),v in zip(reports,suitable,strict=True))
                    found.append((total,thermal,Q(k,4)))
    return min(found,default=None)


def audit(protocol, sources, record):
    blocks,cold,silent,parent = sources
    lead = lead_module()
    common = lead.common
    polygon = common.module('_delayed_polygons',HERE.parent/'continuous-import-optimum-v1.0.4/verification.py')
    engine = common.bindings.module('value')
    previous = {(r['arm'],r['reveal_hour']):r for r in parent if r['grid_limit_kw']==4}
    layers,n = forward(blocks,engine,polygon_audit=polygon)
    require([common.digest(hour) for hour in layers]==record['prefix_layer_sha256'],
            'forward layer reconstruction')
    roles = {(r['grid_limit_kw'],r['arm'],r['reveal_hour'],r['silent_posterior_cold']):r for r in record['frontier']}
    checks = negative = positive_alert = 0
    for h,source in enumerate(layers):
        for q,branches in silent.items():
            mass_silent = Q(1,2)/(1-q)
            mass_alert = 1-mass_silent
            require(mass_alert+mass_silent*q==Q(1,2),'joint probability')
            for i,domain in enumerate(ARMS):
                r = roles.pop((4,domain,h,q))
                reports = [(mass_silent,branches[h][i])]
                if mass_alert:
                    reports.append((mass_alert,cold[h][i]))
                    positive_alert += 1
                best = endpoints(source[i],reports,domain,polygon)
                require(best==(r['import_kwh'],r['fork_thermal_stock_kwh'],r['fork_battery_stock_kwh']),
                        'complete endpoint and lattice optimum')
                if q==0 or h==24 or q==Q(1,2):
                    prior_hour = 24 if q==Q(1,2) else h
                    require(best[0]==previous[domain,prior_hour]['expected_import_kwh'],'accepted scheme boundary')
                negative_role = roles.pop((2,domain,h,q))
                require(negative_role['status']=='INFEASIBLE_COLD_SUPPORT' and negative_role['import_kwh'] is None,
                        'hard cold support at 2 kW')
                checks += 1
                negative += 1
    require(not roles and checks+negative==protocol['expected_frontier_rows'],'complete delivery matrix')
    return {'status':'PASS','freeze_sha256':record['freeze_sha256'],'counts':record['counts'],
            'exact_forward_polygon_support_checks':n,'continuous_and_lattice_root_checks':checks,
            'positive_alert_compositions':positive_alert,'negative_roles_retained':negative,
            'shared_envelope_consolidation':True,'accepted_suffix_proofs_reused':True}
