"""Independent directed rational series with a finer fixed-point scale."""
from fractions import Fraction as Q
from functools import lru_cache

SCALE = 10**75


def ceiling(a,b):
    return -((-a)//b)


def cuts(lo,hi):
    return Q((lo*SCALE).__floor__(),SCALE),Q((hi*SCALE).__ceil__(),SCALE)


@lru_cache(None)
def series(x):
    z = (x-1)/(x+1)
    zlo,zhi = (z*z*SCALE).__floor__(),(z*z*SCALE).__ceil__()
    a,b = (z*SCALE).__floor__(),(z*SCALE).__ceil__()
    lo = hi = 0
    for j in range(94):
        n = 2*j+1
        lo += a//n
        hi += ceiling(b,n)
        a,b = a*zlo//SCALE,ceiling(b*zhi,SCALE)
    tail = 2*Q(b,SCALE)/(189*(1-z*z))
    return Q(2*lo,SCALE),Q(2*hi,SCALE)+tail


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
    a,b = series(x)
    c,d = series(Q(2))
    return cuts(a+k*c,b+k*d)


@lru_cache(None)
def exp(x):
    if x == 0:
        return Q(1),Q(1)
    if x > 0:
        a,b = exp(-x)
        if a == 0:
            raise ValueError('positive exponential outside certified range')
        return 1/b,1/a
    scale = 0
    while x < -Q(1,2):
        x /= 2
        scale += 1
    n,d = -x.numerator,x.denominator
    a = b = lo = hi = SCALE
    for j in range(1,66):
        a,b = a*n//(d*j),ceiling(b*n,d*j)
        if j%2:
            lo,hi = lo-b,hi-a
        else:
            lo,hi = lo+a,hi+b
    hi += ceiling(b*n,d*66)
    for _ in range(scale):
        lo,hi = lo*lo//SCALE,ceiling(hi*hi,SCALE)
    return Q(lo,SCALE),Q(hi,SCALE)


@lru_cache(None)
def entropy(p):
    terms = [(x,log(1/x)) for x in (p,1-p) if x]
    return tuple(sum(x*v[i] for x,v in terms) for i in (0,1))


def lower_bound(p,price,slope,lines):
    floors = []
    for a,b in lines:
        small,large = sorted((a,b-slope))
        z = exp((small-large)/price)[1]
        floors.append(small-price*log(1+z)[1])
    return min(floors)+slope*p+price*entropy(p)[0]


def no_report_strict(p,price,lines):
    ref = min(lines,key=lambda pair:pair[0]+p*(pair[1]-pair[0]))
    for test in lines:
        if test == ref:
            continue
        if sum(w*exp((a-b)/price)[1] for w,a,b in zip((1-p,p),ref,test,strict=True)) >= 1:
            return False
    return True
