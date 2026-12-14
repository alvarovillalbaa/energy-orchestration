"""Construct sharp all-prior gain bounds using exact posterior slope drops."""
from fractions import Fraction as Q

import record

HALF = Q(1,2)


def hinges(pieces):
    result = []
    for (_,t,a,b),(u,_,v,d) in zip(pieces,pieces[1:]):
        record.need(t == u and 0 < t < HALF and a+b*t == v+d*t and b > d, 'positive lower-half slope drops')
        result.append((t,b-d))
    record.need(result and pieces[0][0] == 0 and pieces[-1][1] == 1, 'complete posterior curve')
    return result


def gains(terms,p,e):
    record.need(0 <= p <= 1 and 0 <= e <= min(p,1-p), 'feasible prior and Bayes error')
    low = sum((k*(max(0,t*(1-p)-(1-t)*e)-max(0,t-p)) for t,k in terms),Q(0))
    high = sum((k*(t*(1-p-e)-max(0,t-p)) for t,k in terms),Q(0))
    return low,high


def spread(terms,p,e):
    return sum((k*min((1-2*t)*e,t*(1-p-e)) for t,k in terms),Q(0))


def zero_edge(terms,p):
    t = terms[-1][0]
    return min(p,t*(1-p)/(1-t))


def mass_report(p,e,b):
    return [[1-p-b,e-b],[b,p-e+b]]


def risk(pieces, warm, cold):
    return min(a*(warm+cold)+s*cold for _,_,a,s in pieces)


def profile(terms,p,e):
    low,high = gains(terms,p,e)
    return {'cold_prior':p,'bayes_error':e,'bayes_accuracy':1-e,
            'min_gain_kwh':low,'max_gain_kwh':high,'spread_kwh':high-low}


def peak_certificate(terms):
    grid = [Q(0),*(t for t,_ in terms),HALF]
    diagonal = [{'p':p,'spread_kwh':spread(terms,p,p)} for p in grid]
    ratios = [Q(0),*(t/(1-t) for t,_ in terms),Q(1)]
    normalized = [{'u':u,'spread_per_warm_prior_kwh':2*spread(terms,HALF,u/2)} for u in ratios]
    widest = max(row['spread_kwh'] for row in diagonal)
    ratio_height = max(row['spread_per_warm_prior_kwh'] for row in normalized)
    peaks = [row['p'] for row in diagonal if row['spread_kwh'] == widest]
    ratio = [row['u'] for row in normalized if row['spread_per_warm_prior_kwh'] == ratio_height]
    record.need(len(peaks) == len(ratio) == 1, 'unique envelope maxima on source case')
    return diagonal,normalized,peaks[0],ratio[0]


def execute(pin,protocol):
    half,closure = record.sources()
    curves = {n:[tuple(map(Q,row)) for row in half['posterior_pieces'][n]] for n in record.ARMS}
    terms = hinges(curves[record.ARMS[0]])
    record.need(len(terms) == 6 and terms == hinges(curves[record.ARMS[1]]), 'matched battery gain terms')
    diagonal,normalized,p,ratio = peak_certificate(terms)
    example = {**profile(terms,p,p),'worst_joint_masses':mass_report(p,p,Q(0)),
               'best_joint_masses':mass_report(p,p,p),'expected_import_by_battery':{}}
    for arm,pieces in curves.items():
        example['expected_import_by_battery'][arm] = {
            'without_report_kwh':risk(pieces,1-p,p),
            'worst_report_kwh':sum(risk(pieces,*m) for m in example['worst_joint_masses']),
            'best_report_kwh':sum(risk(pieces,*m) for m in example['best_joint_masses'])}
    rows = []
    for p0 in map(Q,protocol['report_priors']):
        error = min(p0,1-p0,ratio*(1-p0))
        rows.append({'peak_span':profile(terms,p0,error),
                     'majority_accuracy':profile(terms,p0,min(p0,1-p0)),
                     'least_accuracy_boundary_for_guaranteed_gain':1-zero_edge(terms,p0)})
    cuts = [tuple(v) for t,_ in terms for v in ((1,0,-t),(t,1-t,-t))]
    return {**record.header(pin,protocol,half),
            'counts':{'source_cover_intervals':len(closure['posterior_cover']),'slope_drops':len(terms),
                      'half_cover_intervals':len(half['closed_frontier']),'branches':len(half['source_oracle_roles']),
                      'diagonal_candidates':len(diagonal),'normalized_candidates':len(normalized),'report_priors':len(rows)},
            'half_cover_sha256':record.digest(half['closed_frontier']),
            'slope_drops':terms,'domain_vertices':[[0,0],[1,0],[HALF,HALF]],
            'interior_lines':cuts,'maximum_example':example,'diagonal':diagonal,'normalized':normalized,
            'prior_profile_switch':ratio/(1+ratio),'peak_spread_error_ratio':ratio,'reported_priors':rows,
            'battery_cost_difference_affine_kwh':half['lattice_minus_continuous_posterior_affine_kwh']}
