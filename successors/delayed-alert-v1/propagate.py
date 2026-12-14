"""Forward thermal and battery recurrence, and exact report-stage minimization."""

from fractions import Fraction as Q
from itertools import product


def forward(blocks, value, polygon_audit=None):
    stocks = [(None,)*9 for _ in range(7)]
    stocks[0] = tuple(Q(0) if x==1 else None for x in value.GRID)
    forms = [() for _ in range(7)]
    forms[0] = ((Q(1),Q(1),Q(0),Q(0)),)
    result = [(forms,stocks)]
    checks = 0
    for block in blocks:
        pending = [[] for _ in forms]
        lattice = [[None]*9 for _ in stocks]
        for item in block:
            edge = item['edge']
            start,stop = edge['source_state'],edge['target_state']
            f, g = forms[start], stocks[start]
            for raw in item['frames']:
                frame = tuple(raw)
                if polygon_audit is None:
                    costs = value.stage_parts(frame)
                    existing = value.lattice_costs(frame)
                else:
                    costs = polygon_audit.inherited.cost_pieces(frame)
                    existing = polygon_audit.inherited.finite_matrix(frame)
                reverse_cost = tuple((-hi,-lo,-m,b) for lo,hi,m,b in costs)
                candidates = (value.candidates(f,reverse_cost) if polygon_audit is None else
                              polygon_audit.polygons(f,reverse_cost))
                f = value.envelope(candidates)
                if polygon_audit is not None:
                    checks += polygon_audit.verify_envelope(f,candidates)
                g = tuple(min((cost+matrixrow[j] for cost,matrixrow in zip(g,existing,strict=True)
                               if cost is not None and matrixrow[j] is not None),default=None)
                          for j in range(9))
            pending[stop].extend(f)
            for j,cost in enumerate(g):
                last = lattice[stop][j]
                if cost is not None and (last is None or cost<last):
                    lattice[stop][j] = cost
        forms = [value.envelope(segments) for segments in pending]
        if polygon_audit is not None:
            checks += sum(polygon_audit.verify_envelope(f,c) for f,c in zip(forms,pending,strict=True))
        stocks = [tuple(row) for row in lattice]
        result.append((forms,stocks))
    return result,checks


def weight(q):
    return (Q(1,2)-q)/(1-q)


def continuous(prefix, continuations):
    best = None
    for thermal,f in enumerate(prefix):
        pieces = [f]
        weights = [Q(1)]
        for w,row in continuations:
            if w:
                pieces.append(row[thermal])
                weights.append(w)
        for combo in product(*pieces):
            start,end = max(p[0] for p in combo),min(p[1] for p in combo)
            if start>end:
                continue
            slope = sum(w*p[2] for w,p in zip(weights,combo,strict=True))
            x = start if slope>=0 else end
            cost = sum(w*(a*x+b) for w,(_,_,a,b) in zip(weights,combo,strict=True))
            candidate = cost,thermal,x
            if best is None or candidate<best:
                best = candidate
    return best


def lattice(prefix, continuations, inventory):
    result = []
    for thermal,fees in enumerate(prefix):
        for j,cost in enumerate(fees):
            if cost is None:
                continue
            costs = [(w,f[thermal][j]) for w,f in continuations if w]
            if all(x is not None for _,x in costs):
                result.append((cost+sum(w*x for w,x in costs),thermal,inventory[j]))
    return min(result,default=None)
