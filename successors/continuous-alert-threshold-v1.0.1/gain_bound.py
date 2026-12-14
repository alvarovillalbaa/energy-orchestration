"""Evaluate the strengthened bound and the certified exact portion."""

from fractions import Fraction as Q

from threshold_source import need, price, root_gain


def effective(alpha,beta):
    need(0<=beta<=alpha<=1 and beta<1,'oriented probabilities for effective sensitivity')
    return (alpha-beta)/(1-beta)


def scale_gain(row,a,beta):
    return (1-beta)*(row['baseline_lattice_kwh']-price(row['cold_only_limit_curve'],a))


def bounds(row,root,alpha,beta):
    need(0<=beta<=alpha<=1,'oriented likelihoods in [0,1]')
    if alpha==beta or row['hour']==24:
        return [Q(0),Q(0)]
    a = effective(alpha,beta)
    scaled = scale_gain(row,a,beta)
    if not beta:
        return [scaled,scaled]
    immediate = root_gain(root,alpha,beta)
    if row['hour']==0:
        return [immediate,immediate]
    upper = min(scaled,immediate)
    if not upper:
        return [Q(0),Q(0)]
    if row['threshold_status']=='EXACT_ALL_FALSE_POSITIVE_RATES':
        _,right,_ = row['first_segment']
        lower = scale_gain(row,min(a,right),beta)
        need(0<=lower<=upper,'monotonicity and exact first segment')
        return [lower,upper]
    if (alpha,beta)==tuple(row['anchor_probabilities']):
        return [row['observed_gain_kwh']]*2
    return [Q(0),upper]
