"""Directed enclosures using correctly rounded Decimal elementary functions."""
from decimal import Context,Decimal,ROUND_CEILING,ROUND_FLOOR
from fractions import Fraction as Q
from functools import lru_cache

NEAR = Context(prec=48, Emin=-999, Emax=999)
FLOOR = Context(prec=48, rounding=ROUND_FLOOR, Emin=-999, Emax=999)
CEIL = Context(prec=48, rounding=ROUND_CEILING, Emin=-999, Emax=999)
SCALE = 10**24


def bounds(values):
    x,y = values
    return Q((x*SCALE).__floor__(),SCALE),Q((y*SCALE).__ceil__(),SCALE)


@lru_cache(None)
def enclosure(name,x):
    if (name,x) in [('ln',Q(1)),('exp',Q(0))]:
        v = Q(int(name=='exp'))
        return v,v
    a,b = Decimal(x.numerator),Decimal(x.denominator)
    f = getattr(NEAR,name)
    l,h = f(FLOOR.divide(a,b)),f(CEIL.divide(a,b))
    lower = Q(NEAR.next_minus(l)) if l else Q(0)
    upper = Q(NEAR.next_plus(h)) if h else Q(0)
    return lower,upper


@lru_cache(None)
def entropy(q):
    if q in (0,1):
        return Q(0),Q(0)
    a,b = enclosure('ln',q)
    c,d = enclosure('ln',1-q)
    return -q*b-(1-q)*d,-q*a-(1-q)*c


def information(p,reports):
    if reports == [(Q(1),p)]:
        return Q(0),Q(0)
    lo,hi = entropy(p)
    return max(0,lo-sum(w*entropy(q)[1] for w,q in reports)),hi-sum(w*entropy(q)[0] for w,q in reports)


def dual_floor(p,price,slope,lines):
    def minimum(a,b):
        m = min(a,b-slope)
        exp_hi = enclosure('exp',-abs(a-b+slope)/price)[1]
        return m-price*enclosure('ln',1+exp_hi)[1]
    return slope*p+price*entropy(p)[0]+min(minimum(a,b) for a,b in lines)


def no_report_strict(p,price,lines):
    best = min(lines,key=lambda row:row[0]*(1-p)+row[1]*p)
    a,b = best
    return all((1-p)*enclosure('exp',(a-c)/price)[1]+p*enclosure('exp',(b-d)/price)[1] < 1
               for c,d in lines if (c,d)!=best)
