"""Propose posterior pairs and slopes. No proposed value is a certificate."""
from fractions import Fraction as Q
from itertools import combinations
import math

import record

SCALE = 10**15


def entropy(q):
    return -(q*math.log(q)+(1-q)*math.log1p(-q)) if 0<q<1 else 0.


def evaluate(model,p):
    return min((1-p)*a+p*b for a,b in model)


def candidate(model,p,price):
    if not price:
        return 0.,1.,0.,entropy(p)
    a,b = min(model,key=lambda z:(1-p)*z[0]+p*z[1])
    best = evaluate(model,p)-price*entropy(p)
    result = p,p,b-a+price*math.log(p/(1-p)),0.
    for (a,b),(c,d) in combinations(model,2):
        u = math.exp(-(c-a)/price)
        v = math.exp(-(b-d)/price)
        ratio = math.expm1(-(c-a)/price)/math.expm1(-(b-d)/price)
        lo,hi = (v*ratio)/(1+v*ratio),ratio/(u+ratio)
        if lo < p < hi:
            w = (hi-p)/(hi-lo)
            h = w*entropy(lo)+(1-w)*entropy(hi)
            cost = w*evaluate(model,lo)+(1-w)*evaluate(model,hi)-price*h
            if cost < best:
                best = cost
                result = lo,hi,d-a+price*math.log(ratio),max(0.,entropy(p)-h)
    return result


def rational(v):
    return Q(round(v*SCALE),SCALE)


def posterior_pair(v,p):
    return [min(p,rational(v[0])),max(p,rational(v[1]))]


def capacity(model,p,fraction):
    q = float(p)
    target = float(fraction)*entropy(q)
    lower,upper = 0.,1.
    for _ in range(32):
        if candidate(model,q,upper)[3] <= target:
            break
        upper *= 2
    else:
        raise ValueError('capacity price not bracketed')
    for _ in range(52):
        price = (lower+upper)/2
        info = candidate(model,q,price)[3]
        if info > target:
            lower = price
        else:
            upper = price
    a,b = (candidate(model,q,v) for v in (lower,upper))
    price = rational(upper)
    record.need(price>0,'positive interior capacity multiplier')
    return {'multiplier':price,'dual_slope':rational(b[2]),
            'pairs':[posterior_pair(x,p) for x in (a,b)]}


def run(p,prior,model):
    floats = [tuple(map(float,x)) for x in model]
    prices,budgets = {},{}
    for key,q in record.priors(p,prior).items():
        prices[key] = {}
        for tag in p['prices_kwh_per_nat']:
            v = candidate(floats,float(q),float(Q(tag)))
            prices[key][tag] = {'pair':posterior_pair(v,q),'dual_slope':rational(v[2])}
        budgets[key] = {f:capacity(floats,q,Q(f)) for f in p['budget_fractions_of_prior_entropy'] if 0<Q(f)<1}
    return {'prices':prices,'interior_budgets':budgets}
