"""Rational series enclosures for a separate entropy and dual calculation."""
from fractions import Fraction as Q
from functools import lru_cache

SCALE = 10**34


def cuts(low,high):
    return Q((low*SCALE).__floor__(),SCALE),Q((high*SCALE).__ceil__(),SCALE)


@lru_cache(None)
def local_log(x):
    z = (x-1)/(x+1)
    v,acc = z,Q(0)
    for k in range(42):
        acc += v/(2*k+1)
        v *= z*z
    return 2*acc,2*(acc+v/(85*(1-z*z)))


@lru_cache(None)
def log(x):
    if x == 1:
        return Q(0),Q(0)
    if x < 1:
        lo,hi = log(1/x)
        return -hi,-lo
    k = 0
    while x >= 2:
        x /= 2
        k += 1
    a,b = local_log(x)
    c,d = local_log(Q(2))
    return cuts(a+k*c,b+k*d)


@lru_cache(None)
def exp(x):
    if x == 0:
        return Q(1),Q(1)
    if x > 0:
        a,b = exp(-x)
        if a == 0:
            raise ValueError('independent positive exponent outside enclosure domain')
        return 1/b,1/a
    scale = 0
    while x < -Q(1,2):
        x /= 2
        scale += 1
    term = value = Q(1)
    for k in range(1,40):
        term *= x/k
        value += term
    a,b = cuts(value,value+term*x/40)
    for _ in range(scale):
        a,b = cuts(a*a,b*b)
    return a,b


@lru_cache(None)
def entropy(p):
    terms = [(x,log(1/x)) for x in (p,1-p) if x]
    return tuple(sum(x*interval[i] for x,interval in terms) for i in (0,1))


def lower_bound(p,price,slope,lines):
    h = entropy(p)[0]
    floors = []
    for a,b in lines:
        costs = sorted((a,b-slope))
        small,large = costs
        z = exp((small-large)/price)[1]
        floors.append(small-price*log(1+z)[1])
    return min(floors)+slope*p+price*h


def no_report_strict(p,price,lines):
    ref = min(lines,key=lambda pair:pair[0]+p*(pair[1]-pair[0]))
    for test in lines:
        if test == ref:
            continue
        terms = [w*exp((a-b)/price)[1] for w,a,b in zip((1-p,p),ref,test,strict=True)]
        if sum(terms) >= 1:
            return False
    return True
