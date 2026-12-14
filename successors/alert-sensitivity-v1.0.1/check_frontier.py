"""Independent finite Bellman probes and two-sided continuous checks."""

from functools import cache
from fractions import Fraction as Q

from continuous import evidence, make_points, one_query, original_root, threshold_certificate
from sensitivity_inputs import delayed, need, propagate
from lattice import price, threshold


def scalar_lattice(data,alpha,arithmetic):
    blocks = data['blocks']
    cold,warm = data['cold'],data['warm']
    n = len(blocks)
    mass = alpha/2
    tail = [[None if c is None or w is None else (c*(1-alpha)+w)/2
             for c,w in zip(a,b,strict=True)] for a,b in zip(cold[n][1],warm[n][1],strict=True)]
    values = [None]*(n+1)
    for hour in range(n,-1,-1):
        costs = []
        for prefix,alarm,silent in zip(data['forward'][hour][1],cold[hour][1],tail,strict=True):
            costs.extend(f+c*mass+s for f,c,s in zip(prefix,alarm,silent,strict=True)
                         if f is not None and c is not None and s is not None)
        values[hour] = min(costs)
        if hour==0:
            break
        earlier = [[[] for _ in row] for row in tail]
        for block in blocks[hour-1]:
            e = block['edge']
            candidates = tail[e['target_state']]
            for raw in reversed(block['frames']):
                matrix = arithmetic.finite_matrix(tuple(raw))
                candidates = [min(((1-mass)*c+v for c,v in zip(row,candidates,strict=True)
                                   if c is not None and v is not None),default=None) for row in matrix]
            for i,v in enumerate(candidates):
                if v is not None:
                    earlier[e['source_state']][i].append(v)
        tail = [[min(v,default=None) for v in row] for row in earlier]
    return values


def audit(p,data,study):
    polygon = data['common'].module('_sensitivity_polygon_audit',
              delayed.HERE.parent/'continuous-import-optimum-v1.0.4/verification.py')
    f,grouped = propagate.forward(data['blocks'],data['domain'],polygon_audit=polygon)
    need(data['forward']==f,'independent forward recurrence')
    data = {**data,'forward':f}

    @cache
    def independent_at(alpha):
        return scalar_lattice(data,alpha,polygon.inherited)

    points = make_points(data)
    applications = 0
    for query in study['new_continuous_probes']:
        alpha = query['sensitivity']
        need(not any(alpha in row for row in points),'unique new continuous probe')
        values,checks = one_query(data,alpha,verify=True)
        need(values==query['imports_kwh'],'independent continuous probe optimum')
        applications += checks
        for h,v in enumerate(values):
            points[h][alpha] = v
    root,knots = original_root(data)
    lattice_checks = continuous_checks = 0
    for h,rec in enumerate(study['hours']):
        curve = rec['lattice_cost_curve']
        need(rec['hour']==h and curve[0][0]==0 and curve[-1][1]==1 and
             all(a[1]==b[0] for a,b in zip(curve,curve[1:])),'complete hour and sensitivity support')
        for seg,enclosure in zip(curve,rec['continuous_cover'],strict=True):
            a,b,m,c = seg
            for x in (a,(a+b)/2,b):
                need(independent_at(x)[h]==m*x+c,'exact endpoint and strict interior Bellman check')
                lattice_checks += 1
            method,_,witness = evidence(seg,study['lattice_minus_continuous_baseline_kwh'],points[h],root,knots)
            need(enclosure=={'interval':seg[:2],'status':method,'interior_contact':witness},
                 'same continuous certification boundary')
            continuous_checks += 1
        a,b = delayed.ARMS
        baseline_l = data['previous'][h,b,Q(0)]
        baseline_c = data['previous'][h,a,Q(0)]
        perfect_l = data['previous'][h,b,Q(1)]
        perfect_c = data['previous'][h,a,Q(1)]
        th = threshold(curve,baseline_l,perfect_l)
        need(rec['lattice_threshold']==th and rec['continuous_threshold']==
             threshold_certificate(points[h],baseline_c,perfect_c,th,curve,rec['continuous_cover']),'same threshold proof')
        need(rec['support_jumps_kwh']=={'lattice':independent_at(Q(1))[h]-perfect_l,
                                      'continuous':points[h][Q(1)]-perfect_c},'separate perfect support')
    return {'status':'PASS','counts':study['counts'],'freeze_sha256':study['freeze_sha256'],
            'independent_lattice_endpoint_and_midpoint_checks':lattice_checks,
            'unique_lattice_scalar_evaluations':independent_at.cache_info().currsize,
            'continuous_polygon_checks':applications,'continuous_intervals_rechecked':continuous_checks,
            'forward_polygon_checks':grouped,'physical_validation':False}
