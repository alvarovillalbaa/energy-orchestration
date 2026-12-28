"""Verify the exact support envelopes using collapsed hourly transitions."""

from fractions import Fraction as Q
from functools import cache

from false_positive_source import delayed, need, price


def enforce_envelope(curve,offers):
    terms = set(offers)
    if not terms:
        need(not curve,'no feasible policy on this support')
        return 0
    need(curve and curve[0][0]==0 and curve[-1][1]==1 and
         all(x[1]==y[0] for x,y in zip(curve,curve[1:])),'complete closed affine cover')
    checks = 0
    for lo,hi,m,b in curve:
        need(0<=lo<hi<=1 and (m,b) in terms,'every segment is attainable by one candidate')
        for x in (lo,hi):
            need(m*x+b==min(a*x+c for a,c in terms),'dominates every same-support candidate')
            checks += len(terms)
    return checks


def less_sum(left,right):
    return min((a+b for a,b in zip(left,right,strict=True) if a is not None and b is not None),default=None)


def collapsed(data):
    polygon = data['common'].module('_false_positive_polygon',delayed.HERE.parent/'continuous-import-optimum-v1.0.4/verification.py')
    count = len(data['domain'].GRID)

    @cache
    def join(frames):
        cost = tuple(tuple(Q(0) if i==j else None for j in range(count)) for i in range(count))
        for frame in frames:
            reverse = tuple(zip(*polygon.inherited.finite_matrix(frame),strict=True))
            cost = tuple(tuple(less_sum(row,column) for column in reverse) for row in cost)
        return cost

    return [[(item['edge']['source_state'],item['edge']['target_state'],join(tuple(map(tuple,item['frames']))))
             for item in hour] for hour in data['blocks']]


def check_prefix(data,layers,edges):
    size = len(layers[0]['prefix'])
    grid = data['domain'].GRID
    costs = [[Q(0) if t==0 and x==1 else None for x in grid] for t in range(size)]
    for h,layer in enumerate(layers):
        need([list(row) for row in layer['prefix']]==costs,'same prefix under collapsed transition recurrence')
        if h==len(edges):
            break
        updated = [[None for _ in grid] for _ in range(size)]
        for a,b,matrix in edges[h]:
            for j,column in enumerate(zip(*matrix,strict=True)):
                v = less_sum(costs[a],column)
                old = updated[b][j]
                if v is not None and (old is None or v<old):
                    updated[b][j] = v
        costs = updated


def check_suffix(data,layers,edges):
    checks = 0
    for h in reversed(range(len(layers))):
        entry = layers[h]
        suffix = entry['posterior']
        source = [[[] for _ in row] for row in suffix]
        if h==len(edges):
            for t,(cold,warm) in enumerate(zip(data['cold'][h][1],data['warm'][h][1],strict=True)):
                for i,(c,w) in enumerate(zip(cold,warm,strict=True)):
                    if c is not None and w is not None:
                        source[t][i].append((c-w,w))
        else:
            later = layers[h+1]['posterior']
            for a,b,matrix in edges[h]:
                for candidates,row in zip(source[a],matrix,strict=True):
                    candidates.extend((m,v+c) for c,pieces in zip(row,later[b],strict=True) if c is not None
                                      for _,_,m,v in pieces)
        for expected,given in zip(source,suffix,strict=True):
            for offers,curve in zip(expected,given,strict=True):
                checks += enforce_envelope(curve,offers)
    return checks


def candidates(layer,B):
    cold_face,warm_face,threshold,perfect = [],[],[],[]
    for neighborhood in zip(layer['prefix'],layer['posterior'],layer['cold'],layer['warm'],strict=True):
        for prefix,curve,c,w in zip(*neighborhood,strict=True):
            if prefix is None or c is None or w is None:
                continue
            perfect.append(prefix+(c+w)/2)
            for lo,hi,i,j in curve:
                if hi>=Q(1,2):
                    warm_face.append((Q(j-w,2),prefix+(i+j+w)/2))
                if lo>Q(1,2):
                    continue
                original = prefix+(i+2*j)/2
                cold_face.append((Q(c-i-j,2),original))
                for _,end,s,t in curve:
                    if end<Q(1,2):
                        continue
                    difference = i+j-s-t
                    need(original>=B and prefix+(s+2*t)/2>=B,'candidate endpoint on uninformative diagonal')
                    if difference>0:
                        threshold.append(((t-j)/difference,2*(original-B)/difference))
    return cold_face,warm_face,threshold,min(perfect)


def check_forecast(data,layers,hours,old_curves):
    checks = 0
    for h,(layer,new,old) in enumerate(zip(layers,hours,old_curves,strict=True)):
        need(layer['hour']==new['hour']==h and layer['cold']==data['cold'][h][1] and layer['warm']==data['warm'][h][1],
             'report hour and exact singleton costs')
        baseline = new['baseline_lattice_kwh']
        c,w,t,perfect = candidates(layer,baseline)
        for curve,offers in zip((new['cold_only_limit_curve'],new['warm_only_limit_curve'],new['interior_threshold']),
                                (c,w,t),strict=True):
            checks += enforce_envelope(curve,offers)
        curve = new['cold_only_limit_curve']
        knots = {Q(0),Q(1),*(a for a,_,_,_ in curve),*(a for a,_,_,_ in old)}
        need(all(price(curve,x)==price(old,x) for x in knots),'the full earlier cold-only curve is recovered')
        warm = new['warm_only_limit_curve']
        gap = price(warm,Q(0))-perfect
        need(perfect==new['perfect_import_kwh']==price(curve,Q(1)) and
             0<=gap==new['warm_edge_false_positive_jump_kwh'] and
             price(curve,Q(0))==baseline==price(warm,Q(1)),
             'all absent and certain-report endpoints preserved')
        tau = new['both_domain_cold_alert_threshold']
        if tau is not None and t:
            edge = new['interior_threshold']
            need(all(price(edge,beta)>=beta+(1-beta)*tau for beta in {Q(1),*(a for a,_,_,_ in edge)}),
                 'lattice threshold respects the whole-domain analytic zero-gain region')
    return checks
