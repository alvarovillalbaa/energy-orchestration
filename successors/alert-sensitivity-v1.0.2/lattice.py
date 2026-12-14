"""Parametric finite Bellman recurrence over cold-alert sensitivity."""

from fractions import Fraction as Q

from sensitivity_inputs import delayed, need


def hull(lines):
    """The minimum of feasible affine costs, restricted to [0,1]."""
    bases = {}
    for m,b in lines:
        bases[m] = min(b,bases.get(m,b))
    stack = []
    for m in sorted(bases,reverse=True):
        b = bases[m]
        while stack:
            n,c,first = stack[-1]
            cross = (b-c)/(n-m)
            if first is None or cross>first:
                break
            stack.pop()
        stack.append((m,b,cross if len(stack) else None))
    rows = []
    for i,(m,b,start) in enumerate(stack):
        lo = Q(0) if start is None else max(Q(0),start)
        hi = min(Q(1),stack[i+1][2]) if i+1<len(stack) else Q(1)
        if lo<hi:
            rows.append((lo,hi,m,b))
    if rows:
        need(rows[0][0]==0 and rows[-1][1]==1
             and all(a[1]==b[0] for a,b in zip(rows,rows[1:])),'complete affine envelope')
    return tuple(rows)


def price(curve,alpha):
    return next((m*alpha+b for lo,hi,m,b in curve if lo<=alpha<=hi),None)


def lattice_curves(data):
    blocks = data['blocks']
    forward = data['forward']
    cold,warm = data['cold'],data['warm']
    value = data['domain']
    n = len(blocks)
    suffix = [[() if c is None or w is None else ((-c/2,(c+w)/2),)
               for c,w in zip(a,b,strict=True)] for a,b in zip(cold[n][1],warm[n][1],strict=True)]
    curves = [None]*(n+1)
    for hour in range(n,-1,-1):
        candidate = []
        for thermal,inventory in enumerate(forward[hour][1]):
            for j,f in enumerate(inventory):
                C = cold[hour][1][thermal][j]
                if f is not None and C is not None:
                    candidate.extend((m+C/2,b+f) for m,b in suffix[thermal][j])
        curves[hour] = hull(candidate)
        if hour==0:
            break
        paths = [[[] for _ in value.GRID] for _ in suffix]
        for block in blocks[hour-1]:
            edge = block['edge']
            pending = suffix[edge['target_state']]
            for frame in reversed(block['frames']):
                matrix = value.lattice_costs(tuple(frame))
                pending = [tuple(seg[2:] for seg in hull(
                    (m-c/2,b+c) for c,pieces in zip(row,pending,strict=True)
                    if c is not None for m,b in pieces)) for row in matrix]
            for i,segments in enumerate(pending):
                paths[edge['source_state']][i].extend(segments)
        suffix = [[tuple(seg[2:] for seg in hull(lines)) for lines in row] for row in paths]
    return curves


def threshold(curve,baseline,perfect):
    need(price(curve,Q(0))==baseline and all(m<=0 for _,_,m,_ in curve),'valid no-alert and thinning boundary')
    for start,_,m,b in curve:
        if m<0:
            need(m*start+b==baseline,'first improving affine policy')
            return {'status':'EXACT','infimum_positive_sensitivity':start}
    return {'status':'PERFECT_ONLY' if perfect<baseline else 'NO_GAIN','infimum_positive_sensitivity':
            Q(1) if perfect<baseline else None}
