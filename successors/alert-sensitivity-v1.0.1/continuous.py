"""Certify continuous curves or preserve exact sampled gaps."""

from collections import Counter
from fractions import Fraction as Q
import sys

from sensitivity_inputs import delayed, need, posterior, propagate, sensitivity


def original_root(data):
    cover = [r for r in data['closure']['posterior_cover'] if r['arm']==delayed.ARMS[0]]
    need(all(r['maximum_gap_kwh']==0 for r in cover),'old root certified for all posteriors')
    knots = {sensitivity(q) for r in cover for q in (r['left'],r['right']) if 0<=q<=Q(1,2)}

    def evaluate(alpha):
        q = posterior(alpha)
        choices = {r['lower_slope']*q+r['lower_intercept'] for r in cover if r['left']<=q<=r['right']}
        need(len(choices)==1,'unique immediate-alert posterior value')
        return (1-alpha/2)*choices.pop()+alpha/2*data['root_cold'][0]

    return evaluate,knots


def evidence(segment,offset,points,root,root_knots):
    left,right,slope,b = segment

    def expected(x):
        return slope*x+b-offset

    inside = {x:y for x,y in points.items() if left<=x<=right}
    if any(y!=expected(x) for x,y in inside.items()):
        return 'EXACT_PROBE_DIFFERS',[],None
    interior = min((x for x in inside if left<x<right),default=None)
    tests = {left,right}|{x for x in root_knots if left<x<right}
    if all(root(x)==expected(x) for x in tests):
        if interior is not None:
            return 'IMMEDIATE_CURVE_LOWER_BOUND',[],interior
        return 'PENDING',[(left+right)/2],None
    if left in inside and right in inside and interior is not None:
        return 'THREE_AFFINE_CONTACTS',[],interior
    missing = [x for x in (left,right) if x not in inside]
    if interior is None:
        missing.append((left+right)/2)
    return 'PENDING',missing,None


def one_query(data,alpha,verify=False):
    # The previous Bellman solver is immutable. The separate polygon audit
    # checks the transient certificate, so no new large tapes are retained.
    lead,common = data['lead'],data['common']
    saved = sys.modules.get('record')
    sys.modules['record'] = lead
    try:
        planner = common.module('_sensitivity_lead_planner',delayed.LEAD/'planner.py')
        verifier = common.module('_sensitivity_lead_verify',delayed.LEAD/'verification.py') if verify else None
    finally:
        if saved is None:
            sys.modules.pop('record',None)
        else:
            sys.modules['record'] = saved
    n = len(data['blocks'])
    cold,warm = data['cold'][n],data['warm'][n]
    q = posterior(alpha)
    value = data['domain']
    terminal = []
    for a,b in zip(cold[0],warm[0],strict=True):
        candidates = [(max(lo,left),min(hi,right),q*m+(1-q)*s,q*c+(1-q)*t)
                      for lo,hi,m,c in a for left,right,s,t in b if max(lo,left)<=min(hi,right)]
        segments = value.envelope(candidates)
        if verify:
            verifier.vertices.verify_envelope(segments,candidates)
        terminal.append(segments)
    finite = [tuple(None if c is None or w is None else q*c+(1-q)*w for c,w in zip(a,b,strict=True))
              for a,b in zip(cold[1],warm[1],strict=True)]
    result = planner.solve(data['blocks'],(terminal,finite))
    support_checks = 0
    if verify:
        support_checks = verifier.verify_prefix(result,data['blocks'],(terminal,finite))['grouped_exact_applications']
        endpoint_auditor = common.module('_sensitivity_fork_audit',delayed.HERE/'audit.py')
    observed = []
    for h,states in enumerate(data['forward']):
        mass = alpha/2
        reports = [(1-mass,result['layers'][h])]
        if mass:
            reports.append((mass,data['cold'][h][0]))
        if verify:
            best = endpoint_auditor.endpoints(states[0],reports,delayed.ARMS[0],verifier.vertices)
        else:
            best = propagate.continuous(states[0],reports)
        need(best is not None,'hard support at every tested continuous sensitivity')
        observed.append(best[0])
    return observed,support_checks


def make_points(data):
    count = len(data['forward'])
    return [{a:value for (hour,arm,a),value in data['previous'].items()
             if hour==h and arm==delayed.ARMS[0] and a<1} for h in range(count)]


def continuous_cover(p,data,curves,lattice_baseline):
    root,knots = original_root(data)
    points = make_points(data)
    baseline = points[0][Q(0)]
    offset = lattice_baseline-baseline
    queries = []
    # Always check the perfect-minus endpoint for the retained hard support.
    query = Q(1)
    while True:
        values,_ = one_query(data,query)
        queries.append({'sensitivity':query,'imports_kwh':values})
        for h,v in enumerate(values):
            points[h][query] = v
        relevance = Counter()
        for h,curve in enumerate(curves):
            hit_decline = False
            for seg in curve:
                mode,missing,_ = evidence(seg,offset,points[h],root,knots)
                if not hit_decline and seg[2]<0:
                    relevance.update({x:1000 for x in missing})
                    hit_decline = True
                relevance.update(missing)
        if not relevance or len(queries)>=p['maximum_new_continuous_queries']:
            break
        query = min(relevance,key=lambda x:(-relevance[x],x))
    hours = []
    for h,curve in enumerate(curves):
        pieces = []
        for segment in curve:
            method,_,witness = evidence(segment,offset,points[h],root,knots)
            pieces.append({'interval':segment[:2],'status':method,'interior_contact':witness})
        hours.append(pieces)
    return points,queries,hours,offset


def threshold_certificate(points,baseline,perfect,lattice,curve,cover):
    if lattice['status']=='EXACT':
        u = lattice['infimum_positive_sensitivity']
        i = next(j for j,seg in enumerate(curve) if seg[0]==u and seg[2]<0)
        if cover[i]['status'] in ('THREE_AFFINE_CONTACTS','IMMEDIATE_CURVE_LOWER_BOUND'):
            return dict(lattice)
    no_value = [a for a,v in points.items() if v==baseline]
    gain = [a for a,v in points.items() if v<baseline]
    if perfect<baseline:
        gain.append(Q(1))
    if not gain and points.get(Q(1))==baseline:
        return {'status':'NO_GAIN','infimum_positive_sensitivity':None}
    if not gain:
        return {'status':'UNRESOLVED','sensitivity_bracket':[max(no_value),Q(1)]}
    if points.get(Q(1))==baseline and perfect<baseline:
        return {'status':'PERFECT_ONLY','infimum_positive_sensitivity':Q(1)}
    return {'status':'UNRESOLVED','sensitivity_bracket':[max(no_value),min(gain)]}
