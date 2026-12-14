"""Audit whole slivers with unnormalized report-policy cost planes."""
from fractions import Fraction as Q
from itertools import combinations

import record

HALF = Q(1,2)
ENDS = {(Q(0),Q(0)), (Q(1),Q(-1))}
SYM = (HALF,-HALF)
VALUES = ('minimum_gain','maximum_binary_gain','symmetric_gain')
TRACKS = ('minimum_witness_beta','maximum_witness_beta')


def evaluate(line, x):
    base, slope = map(Q,line)
    return base+slope*x


def risk(lines, warm, cold):
    record.need(warm >= 0 and cold >= 0, 'nonnegative report masses')
    return min(warm*offset+cold*(offset+slope) for offset,slope in lines)


def gain(lines, d, beta, prior_cost=None):
    if prior_cost is None:
        prior_cost = risk(lines,HALF,HALF)
    alpha = beta+d
    return prior_cost-risk(lines,beta/2,alpha/2)-risk(lines,(1-beta)/2,(1-alpha)/2)


def source_curves(parent):
    curves, imports = {},{}
    for arm in record.ARMS:
        raw = [r for r in parent['posterior_cover'] if r['arm']==arm]
        slices = []
        for row in raw:
            lo,hi = (record.numeric(row[n]) for n in ('left','right'))
            line = tuple(record.numeric(row[n]) for n in ('upper_intercept','upper_slope'))
            record.need(row['status']=='EXACT_FULL_SUPPORT_VALUE' and record.numeric(row['maximum_gap_kwh'])==0 and line==tuple(record.numeric(row[n]) for n in ('lower_intercept','lower_slope')), 'closed parent slice')
            record.need(lo==(slices[-1][1] if slices else 0) and lo<hi, 'parent slice coverage')
            slices.append((lo,hi,*line))
        record.need(slices[-1][1]==1, 'parent cover right endpoint')
        lines = set(row[2:] for row in slices)
        for a,b,offset,slope in slices:
            for p in (a,b):
                record.need(risk(lines,1-p,p)==offset+slope*p, 'parent lower envelope equality')
        active = []
        for a,b,offset,slope in slices:
            if active and active[-1][2:]==(offset,slope):
                a = active.pop()[0]
            active.append((a,b,offset,slope))
        record.need(len(active)==7, 'seven distinct active pieces')
        curves[arm] = active
        singleton = {}
        for branch,warm,cold in [('heating-warm',Q(1),Q(0)),('heating-cold',Q(0),Q(1))]:
            rows = [r for r in parent['source_branch_oracle_roles'] if r['arm']==arm and r['grid_limit_kw']==4 and r['branch']==branch]
            record.need(len(rows)==1 and rows[0]['status']=='REUSED_ATTAINING_ORACLE', 'valid singleton source oracle')
            singleton[branch] = record.numeric(rows[0]['optimum_import_kwh'])
            record.need(singleton[branch]==risk(lines,warm,cold), 'individual support continuity')
        w,c = singleton['heating-warm'],singleton['heating-cold']
        imports[arm] = {'warm_only_import_kwh':w,'cold_only_import_kwh':c,
            'perfect_import_kwh':(w+c)/2,'unconditional_import_kwh':risk(lines,HALF,HALF)}
        for row in parent['summary']:
            if row['arm']==arm and row['grid_limit_kw']==4:
                rho = record.numeric(row['reliability'])
                expected = imports[arm]['unconditional_import_kwh']-gain(lines,2*rho-1,1-rho)
                record.need(all(record.numeric(v)==expected for v in row['expected_import_kwh_interval']), 'registered symmetric likelihood identity')
    return curves,imports


def plane_crossings(lines):
    slopes = []
    for (a,b),(c,e) in combinations(sorted(lines),2):
        warm,cold = a-c,(a+b)-(c+e)
        common = warm+cold
        if common:
            slopes.append(-cold/common)
    return {(offset,slope) for slope in slopes for offset in (Q(0),Q(1))}


def certify_frontier(rows,lines,full):
    boundaries = plane_crossings(lines)|ENDS
    comparisons = 0
    cursor = Q(0)
    previous = None
    for row in rows:
        record.need(set(row) == {'left_d','right_d',*VALUES,*TRACKS}, 'complete frontier row fields')
        lo,hi = map(Q,[row['left_d'],row['right_d']])
        record.need(lo==cursor and lo<hi<=1, 'complete closed accuracy cover')
        cursor = hi
        lower,upper = [tuple(map(Q,row[k])) for k in TRACKS]
        record.need(upper in ENDS, 'convex maximum attained at an endpoint')
        for track in (lower,upper,SYM):
            for d in (lo,hi):
                record.need(0<=evaluate(track,d)<=1-d, 'witness channel remains legal')
        if previous is not None:
            record.need(all(evaluate(previous[k],lo)==evaluate(row[k],lo) for k in VALUES), 'continuous extrema')
        previous = row
        for track in boundaries|{lower,upper,SYM}:
            a,s = track
            cuts = {lo,hi}
            for origin,derivative in boundaries:
                if derivative!=s and lo < (event:=(origin-a)/(s-derivative)) < hi:
                    cuts.add(event)
            cuts = sorted(cuts)
            for start,stop in zip(cuts,cuts[1:]):
                mid = (start+stop)/2
                if not 0<=evaluate(track,mid)<=1-mid:
                    continue
                for d in (start,stop):
                    actual = gain(lines,d,evaluate(track,d))
                    mn,mx,sy = (evaluate(row[k],d) for k in VALUES)
                    record.need(0<=mn<=actual<=mx<=d*full and mn<=sy<=mx, 'sharp channel gain enclosure')
                    for target,bound in [(lower,mn),(upper,mx),(SYM,sy)]:
                        if track==target:
                            record.need(actual==bound, 'replay attained or symmetric channel')
                    comparisons += 1
    record.need(cursor==1, 'accuracy cover right endpoint')
    return comparisons


def validate_summary(report, protocol, full):
    rows = report['closed_frontier']
    knots = sorted({Q(row[k]) for row in rows for k in ('left_d','right_d')})

    def values(d):
        piece = next(r for r in rows if Q(r['left_d'])<=d<=Q(r['right_d']))
        return {k:evaluate(piece[k],d) for k in VALUES+TRACKS}|{'d':d,'accuracy':(1+d)/2,'maximum_finite_alphabet_gain':d*full}

    record.need(record.encoded(report['report_values'])==record.encoded([values(Q(d)) for d in protocol['report_separations']]), 'exact sample display')
    definitions = {'binary_spread': ('maximum_binary_gain','minimum_gain'),
        'symmetric_gain_loss_from_best_binary': ('maximum_binary_gain','symmetric_gain'),
        'symmetric_gain_above_worst_channel': ('symmetric_gain','minimum_gain'),
        'erasure_gain_above_best_binary': ('maximum_finite_alphabet_gain','maximum_binary_gain')}
    expected = {}
    for name,(a,b) in definitions.items():
        candidates = [(values(d)[a]-values(d)[b],d) for d in knots]
        peak = max(v for v,_ in candidates)
        d = min(d for v,d in candidates if v==peak)
        expected[name] = values(d)|{'gain_gap_kwh':peak}
    record.need(record.encoded(report['largest_gaps'])==record.encoded(expected), 'exact global spread maxima')


def check(report,pin,study_sha,protocol):
    parent = record.parent()
    curves,imports = source_curves(parent)
    header = record.header(pin,protocol,parent)
    record.need(set(report) == set(header)|{'posterior_pieces','basis_imports_kwh','closed_frontier','report_values','largest_gaps',
        'perfect_information_gain_kwh','any_finite_alphabet_sharp_lower_is_binary_minimum','any_finite_alphabet_sharp_upper_is_erasure',
        'lattice_minus_continuous_posterior_affine_kwh','lattice_minus_continuous_half_prior_kwh','counts'}, 'complete study fields')
    for name, value in header.items():
        record.need(record.encoded(report[name])==record.encoded(value), 'study provenance or claim scope')
    record.need(record.encoded(report['posterior_pieces'])==record.encoded(curves) and record.encoded(report['basis_imports_kwh'])==record.encoded(imports), 'posterior parent joins')
    w,l = record.ARMS
    full = imports[w]['unconditional_import_kwh']-imports[w]['perfect_import_kwh']
    offset = imports[l]['warm_only_import_kwh']-imports[w]['warm_only_import_kwh']
    slope = imports[l]['cold_only_import_kwh']-imports[w]['cold_only_import_kwh']-offset
    checks = {}
    for arm,pieces in curves.items():
        lines = {row[2:] for row in pieces}
        checks[arm] = certify_frontier(report['closed_frontier'], lines, full)
    refinement = {p for pieces in curves.values() for row in pieces for p in row[:2]}
    for p in refinement:
        diff = risk({r[2:] for r in curves[l]},1-p,p)-risk({r[2:] for r in curves[w]},1-p,p)
        record.need(diff==offset+slope*p, 'all-interval affine battery difference')
    record.need(Q(report['perfect_information_gain_kwh'])==full and list(map(Q,report['lattice_minus_continuous_posterior_affine_kwh']))==[offset,slope] and Q(report['lattice_minus_continuous_half_prior_kwh'])==offset+slope/2, 'reported affinity and full information')
    record.need(report['any_finite_alphabet_sharp_lower_is_binary_minimum'] is report['any_finite_alphabet_sharp_upper_is_erasure'] is True, 'finite-signal theorem metadata')
    validate_summary(report,protocol,full)
    counts = {'source_intervals':59,'active_pieces_per_battery':7,'source_branch_oracles':8,
        'frontier_intervals':len(report['closed_frontier']),'report_rows':len(protocol['report_separations'])}
    record.need(record.encoded(report['counts'])==record.encoded(counts), 'complete report counts')
    return {'status':'PASS','version':record.VERSION,'study_sha256':study_sha,'freeze_sha256':pin,'counts':counts,
        'event_endpoint_checks':checks,'source_affinity_knots_rebuilt':len(refinement),'individual_endpoint_optima_checked':4,
        'primary_hinge_module_imported':False,'source_dispatch_recomputed':False,'physical_validation':False}
