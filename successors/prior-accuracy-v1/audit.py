"""Verify the complete gain surface from affine report-policy costs."""
from fractions import Fraction as Q
from itertools import combinations

import record

HALF = Q(1,2)


def match(value,expected,reason):
    record.need(record.encoded(value) == record.encoded(expected),reason)


def risk(lines,masses):
    warm,cold = masses
    record.need(min(warm,cold) >= 0,'nonnegative joint report mass')
    return min(a*warm+(a+b)*cold for a,b in lines)


def finite_upper(lines,p,e):
    w,c = 1-p-e,p-e
    refined = [(w,Q(0)),(e,e),(Q(0),c)]
    return risk(lines,(1-p,p))-sum(risk(lines,row) for row in refined)


def channels(p,e):
    """The Bayes-labeled reports at the two edges of the confusion segment."""
    return [((1-p,e),(Q(0),p-e)),((1-p-e,Q(0)),(e,p))]


def inspect(lines,p,e):
    lower,upper = channels(p,e)
    baseline = risk(lines,(1-p,p))
    values = [baseline-sum(risk(lines,m) for m in rows) for rows in (lower,upper)]
    return {'cold_prior':p,'bayes_error':e,'bayes_accuracy':1-e,
            'min_gain_kwh':values[0],'max_gain_kwh':values[1],'spread_kwh':values[1]-values[0]}


def vertices(lines):
    points = set()
    for (a,b,c),(d,e,f) in combinations([tuple(map(Q,line)) for line in lines],2):
        determinant = a*e-b*d
        if determinant:
            p,error = (b*f-c*e)/determinant,(c*d-a*f)/determinant
            if 0 <= p <= 1 and 0 <= error <= min(p,1-p):
                points.add((p,error))
    return sorted(points)


def breakpoints(pieces):
    result = []
    for (_,hi,a,b),(lo,_,x,y) in zip(pieces,pieces[1:]):
        record.need(b > y and a != x,'strict source cost change')
        pos = (x-a)/(b-y)
        record.need(pos == lo == hi and 0 < pos < HALF,'source changes below the Bayes boundary')
        result.append((pos,b-y))
    return result


def transformed_gain(terms,p,reports):
    return sum(k*(sum(max(0,c-t*(w+c)) for w,c in reports)-max(0,p-t)) for t,k in terms)


def verify_half(lines,half,cuts):
    points = sorted({p for r in half['closed_frontier'] for p in (Q(r['left_d']),Q(r['right_d']))} |
                    {1-e*2 for p,e in cuts if p == HALF})
    for d in points:
        e = (1-d)/2
        direct = inspect(lines,HALF,e)
        matching = [r for r in half['closed_frontier'] if Q(r['left_d']) <= d <= Q(r['right_d'])]
        record.need(bool(matching),'half-prior source cover')
        for row in matching:
            for source,new in [('minimum_gain','min_gain_kwh'),('maximum_binary_gain','max_gain_kwh')]:
                a,b = map(Q,row[source])
                record.need(a+b*d == direct[new],'complete half-prior overlap')
    return len(points)


def check(report,pin,study_sha,protocol):
    half,closure = record.sources()
    for key,value in record.header(pin,protocol,half).items():
        match(report[key],value,'audited study header')
    reconstructed,imports = record.reconstruct_source_curves(closure)
    match(half['basis_imports_kwh'],imports,'source singleton and half-prior costs')
    for arm in record.ARMS:
        match(half['posterior_pieces'][arm],reconstructed[arm],'independent 59-source-interval reconstruction')
    ref, lattice = (reconstructed[n] for n in record.ARMS)
    terms = breakpoints(ref)
    record.need(len(terms) == 6 and terms == breakpoints(lattice),'six shared exact changes')
    match(report['slope_drops'],terms,'exact slope drops')
    affine = [lattice[0][i]-ref[0][i] for i in (2,3)]
    for a,b in zip(ref,lattice,strict=True):
        record.need(a[:2] == b[:2] and [b[i]-a[i] for i in (2,3)] == affine,'channel-independent battery contrast')
    match(report['battery_cost_difference_affine_kwh'],affine,'exact battery contrast')
    record.need(report['half_cover_sha256'] == record.digest(half['closed_frontier']),'accepted half-prior coverage')

    triangle = [[0,0],[1,0],[HALF,HALF]]
    cuts = [(1,0,-t) if i == 0 else (t,1-t,-t) for t,_ in terms for i in (0,1)]
    match(report['domain_vertices'],triangle,'complete feasible triangle')
    match(report['interior_lines'],cuts,'all active risk partition lines')
    events = vertices([*[(Q(a),Q(b),Q(c)) for a,b,c in cuts],(0,1,0),(-1,1,0),(1,1,-1),(1,0,-HALF)])
    base = [s[2:] for s in ref]
    domain_values = []
    half_checks = 0
    for curve in (ref,lattice):
        lines = [s[2:] for s in curve]
        slab = []
        for p,e in events:
            point = inspect(lines,p,e)
            record.need(0 <= point['min_gain_kwh'] <= point['max_gain_kwh'] == finite_upper(lines,p,e),
                        'binary edges and upper finite-alphabet cost')
            for rows, key in zip(channels(p,e), ('min_gain_kwh','max_gain_kwh'),strict=True):
                record.need(sum(w for w,c in rows) == 1-p and sum(c for w,c in rows) == p and
                            sum(min(w,c) for w,c in rows) == e, 'conserved masses and Bayes error')
                record.need(transformed_gain(terms,p,rows) == point[key],'rational formula on all arrangement vertices')
            slab.append(point)
        half_checks += verify_half(lines,half,events)
        domain_values.append(slab)
    match(domain_values[0],domain_values[1],'battery values agree at every arrangement vertex')
    top = max(row['spread_kwh'] for row in domain_values[0])
    global_points = [row for row in domain_values[0] if row['spread_kwh'] == top]
    record.need(len(global_points) == 1,'unique complete-domain optimum vertex')
    winner = global_points[0]
    p,e = winner['cold_prior'],winner['bayes_error']
    record.need(p == e and p < HALF and winner['min_gain_kwh'] == 0,'majority accuracy maximum')
    lo,hi = channels(p,e)
    costs = {}
    for name,curve in reconstructed.items():
        lines = [s[2:] for s in curve]
        costs[name] = {'without_report_kwh':risk(lines,(1-p,p)),'worst_report_kwh':sum(risk(lines,m) for m in lo),
                       'best_report_kwh':sum(risk(lines,m) for m in hi)}
    match(report['maximum_example'],{**winner,'worst_joint_masses':lo,'best_joint_masses':hi,
                                      'expected_import_by_battery':costs},'complete maximum witness')
    diagonal = [{'p':q,'spread_kwh':inspect(base,q,q)['spread_kwh']}
                for q in [Q(0),*(t for t,_ in terms),HALF]]
    match(report['diagonal'],diagonal,'all majority-edge extrema candidates')

    line_error = sorted({e for p,e in events if p == HALF})
    normalized = [{'u':2*e,'spread_per_warm_prior_kwh':2*inspect(base,HALF,e)['spread_kwh']} for e in line_error]
    match(report['normalized'],normalized,'all normalized-kink candidates')
    peak = max(r['spread_per_warm_prior_kwh'] for r in normalized)
    maxima = [r['u'] for r in normalized if r['spread_per_warm_prior_kwh'] == peak]
    record.need(len(maxima) == 1,'unique maximum normalized spread')
    ratio = maxima[0]
    transition = ratio/(1+ratio)
    match(report['peak_spread_error_ratio'],ratio,'normalized optimum')
    match(report['prior_profile_switch'],transition,'peak prior cutoff')

    def at(q):
        error = min(q,1-q,ratio*(1-q))
        zero = min(q, (1-q)*terms[-1][0]/(1-terms[-1][0]))
        return {'peak_span':inspect(base,q,error),'majority_accuracy':inspect(base,q,min(q,1-q)),
                'least_accuracy_boundary_for_guaranteed_gain':1-zero}

    reported = [at(q) for q in map(Q,protocol['report_priors'])]
    match(report['reported_priors'],reported,'all authored reporting slices')
    prior_knots = sorted({p for p,_ in events}|set(map(Q,protocol['report_priors'])))
    slice_checks = 0
    for q in prior_knots:
        ceiling = min(q,1-q)
        checks = sorted({0,ceiling}|{t*(1-q)/(1-t) for t,_ in terms if t*(1-q)/(1-t) <= ceiling})
        row = at(q)
        floor = 1-row['least_accuracy_boundary_for_guaranteed_gain']
        for x in checks:
            point = inspect(base,q,x)
            record.need(point['spread_kwh'] <= row['peak_span']['spread_kwh'] and
                        (point['min_gain_kwh'] == 0) == (x >= floor),'prior profile and zero-gain edge')
            slice_checks += 1
    counts = {'source_cover_intervals':len(closure['posterior_cover']),'slope_drops':len(terms),
              'half_cover_intervals':len(half['closed_frontier']),'branches':len(half['source_oracle_roles']),
              'diagonal_candidates':len(diagonal),'normalized_candidates':len(normalized),'report_priors':len(reported)}
    match(report['counts'],counts,'audited semantic counts')
    return {'status':'PASS','freeze_sha256':pin,'study_sha256':study_sha,'counts':counts,
            'complete_prior_error_domain':True,'arrangement_vertices_per_battery':len(events),
            'half_prior_points_checked_both_batteries':half_checks,'prior_slice_checks':slice_checks,
            'optimizer_imported':False,'physical_validation':False}
