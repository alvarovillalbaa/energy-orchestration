"""Solve and audit the two supported conditional continuations at the anchor."""

from fractions import Fraction as Q
import sys

from threshold_source import delayed, need
from propagate import continuous, forward


def engine(data):
    common,lead = data['common'],data['lead']
    saved = sys.modules.get('record')
    sys.modules['record'] = lead
    try:
        planner = common.module('_continuous_threshold_planner',delayed.LEAD/'planner.py')
        verifier = common.module('_continuous_threshold_verifier',delayed.LEAD/'verification.py')
    finally:
        if saved is None:
            sys.modules.pop('record',None)
        else:
            sys.modules['record'] = saved
    forks = common.module('_continuous_threshold_fork_audit',delayed.HERE/'audit.py')
    return planner,verifier,forks


def probabilities(alpha,beta):
    need(0<beta<alpha<1,'anchor keeps both branches in both reports')
    seen,quiet = (alpha+beta)/2,1-(alpha+beta)/2
    return [(seen,alpha/(2*seen)),(quiet,(1-alpha)/(2*quiet))]


def terminal(data,p):
    n = len(data['blocks'])
    cold,warm = data['cold'][n],data['warm'][n]
    value = data['domain']
    continuous = [value.envelope([(max(x,y),min(X,Y),p*m+(1-p)*r,p*b+(1-p)*s)
                                 for x,X,m,b in a for y,Y,r,s in c if max(x,y)<=min(X,Y)])
                  for a,c in zip(cold[0],warm[0],strict=True)]
    lattice = [tuple(None if c is None or w is None else p*c+(1-p)*w for c,w in zip(a,b,strict=True))
               for a,b in zip(cold[1],warm[1],strict=True)]
    return continuous,lattice


def solve(data,alpha,beta):
    planner,verifier,forks = engine(data)
    probs = probabilities(alpha,beta)
    source = [terminal(data,p) for _,p in probs]
    results = [planner.solve(data['blocks'],end) for end in source]
    values = []
    for h,(prefix,_) in enumerate(data['forward']):
        reports = [(w,fit['layers'][h]) for (w,_),fit in zip(probs,results,strict=True)]
        cost,thermal,inventory = continuous(prefix,reports)
        point = data['domain'].at
        values.append({'import_kwh':cost,'thermal_state':thermal,'battery_inventory_kwh':inventory,
                       'prefix_kwh':point(prefix[thermal],inventory),
                       'conditional_import_kwh':[point(curves[thermal],inventory) for _,curves in reports]})
    return probs,source,results,values,verifier,forks


def validate(data,solved):
    probs,source,results,values,verifier,forks = solved
    n = len(data['blocks'])
    independent,forward_checks = forward(data['blocks'],data['domain'],polygon_audit=verifier.vertices)
    need(independent==data['forward'],'independent common prefix')
    terminal_checks = grouped = transforms = 0
    for (_,p),(curves,lattice),fit in zip(probs,source,results,strict=True):
        A,B = (data[key][n] for key in ('cold','warm'))
        for j,curve in enumerate(curves):
            choices = []
            for lo,hi,slope,intercept in B[0][j]:
                for a,b,m,d in A[0][j]:
                    x,y = max(a,lo),min(b,hi)
                    if x<=y:
                        choices.append((x,y,slope+p*(m-slope),intercept+p*(d-intercept)))
            terminal_checks += verifier.vertices.verify_envelope(curve,choices)
            finite = tuple(None if c is None or w is None else w+p*(c-w)
                           for c,w in zip(A[1][j],B[1][j],strict=True))
            need(lattice[j]==finite,'independent weighted terminal costs')
        cert = verifier.verify_prefix(fit,data['blocks'],(curves,lattice))
        grouped += cert['grouped_exact_applications']
        transforms += cert['verified_quarter_transforms']
    for h,((prefix,_),row) in enumerate(zip(independent,values,strict=True)):
        reports = [(w,fit['layers'][h]) for (w,_),fit in zip(probs,results,strict=True)]
        expected = forks.endpoints(prefix,reports,delayed.ARMS[0],verifier.vertices)
        chosen = (row['import_kwh'],row['thermal_state'],row['battery_inventory_kwh'])
        need(expected==chosen,'exact common carried-state optimum from independent endpoints')
        _,t,x = expected
        read = verifier.vertices.inherited.point_value
        fees = [read(curve[t],x) for _,curve in reports]
        need(read(prefix[t],x)==row['prefix_kwh'] and fees==row['conditional_import_kwh'] and
             row['prefix_kwh']+sum(v*w for (w,_),v in zip(probs,fees,strict=True))==row['import_kwh'],
             'each exact fork cost reconciles at the same state')
    return {'forward_polygon_checks':forward_checks,'terminal_polygon_checks':terminal_checks,
            'conditional_polygon_checks':grouped,'quarter_transform_checks':transforms,
            'independent_carried_state_minima':len(values)}
