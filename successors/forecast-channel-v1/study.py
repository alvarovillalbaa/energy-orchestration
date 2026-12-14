"""Sharp forecast-gain envelopes from positive posterior slope drops."""
from fractions import Fraction as Q
from itertools import combinations

import record

HALF = Q(1, 2)
LOWER, UPPER, SYMMETRIC = (Q(0), Q(0)), (Q(1), Q(-1)), (HALF, -HALF)


def at(line, d):
    return line[0]+d*line[1]


def crossings(lines, low, high):
    xs = {low, high}
    for (a,b), (c,e) in combinations(lines, 2):
        if b != e and low < (x := (c-a)/(b-e)) < high:
            xs.add(x)
    return sorted(xs)


def posterior_pieces(source, arm):
    result = []
    for row in source['posterior_cover']:
        if row['arm'] != arm:
            continue
        lo, hi, intercept, slope, gap = [record.numeric(row[k]) for k in ['left','right','lower_intercept','lower_slope','maximum_gap_kwh']]
        record.need(gap == 0 and row['status'] == 'EXACT_FULL_SUPPORT_VALUE' and row['lower_intercept'] == row['upper_intercept'] and row['lower_slope'] == row['upper_slope'], 'exact parent slice')
        record.need(lo == (result[-1][1] if result else 0) and lo < hi, 'contiguous parent slices')
        if result and (intercept,slope) == result[-1][2:]:
            result[-1] = (result[-1][0], hi, intercept, slope)
        else:
            result.append((lo, hi, intercept, slope))
    record.need(len(result) == 7 and result[-1][1] == 1, 'complete active parent pieces')
    return result


def hinges(pieces):
    result = []
    for (_, t, a, b), (u, _, c, e) in zip(pieces, pieces[1:]):
        record.need(t == u and a+b*t == c+e*t and b>e, 'continuous strictly concave break')
        constant = (t-HALF) if t < HALF else Q(0)
        result.append((b-e, constant, (1-t)/2, (1-2*t)/2))
    return result


def gain_at(terms, d, b):
    return sum((size*max(Q(0),a+q*d+r*b) for size,a,q,r in terms), Q(0))


def gain_line(terms, track, probe):
    active = [((a+r*track[0])*size, (q+r*track[1])*size)
              for size,a,q,r in terms if a+q*probe+r*at(track,probe) > 0]
    return tuple(sum((v[i] for v in active), Q(0)) for i in range(2))


def frontier(terms):
    roots = {(-a/r,-q/r) for _,a,q,r in terms if r}
    tracks = sorted({LOWER, UPPER, SYMMETRIC}|roots)
    cuts = crossings(tracks, Q(0), Q(1))
    result = []
    for lo, hi in zip(cuts,cuts[1:]):
        middle = (lo+hi)/2
        candidates = {r: gain_line(terms,r,middle) for r in sorted({LOWER,UPPER}|roots) if 0 <= at(r,middle) <= 1-middle}
        upper = {r: candidates[r] for r in (LOWER,UPPER)}
        sym = gain_line(terms,SYMMETRIC,middle)
        subcuts = crossings(set(candidates.values()),lo,hi)
        for left,right in zip(subcuts,subcuts[1:]):
            d = (left+right)/2
            worst = min(candidates, key=lambda r: (at(candidates[r],d), at(r,d)))
            best = min(upper, key=lambda r: (-at(upper[r],d), at(r,d)))
            row = {'left_d': left, 'right_d': right, 'minimum_gain': candidates[worst], 'maximum_binary_gain': upper[best],
                'symmetric_gain': sym, 'minimum_witness_beta': worst, 'maximum_witness_beta': best}
            if result and all(row[k] == result[-1][k] for k in row if k not in {'left_d','right_d'}):
                result[-1]['right_d'] = right
            else:
                result.append(row)
    return result


def compare(rows, separations, full_gain):
    points = sorted({r[k] for r in rows for k in ('left_d','right_d')})

    def values(d):
        row = next(r for r in rows if r['left_d'] <= d <= r['right_d'])
        values = {k: at(row[k],d) for k in ['minimum_gain','maximum_binary_gain','symmetric_gain','minimum_witness_beta','maximum_witness_beta']}
        return {'d': d, 'accuracy': (1+d)/2, 'maximum_finite_alphabet_gain': d*full_gain, **values}

    bounds = {'binary_spread': ('maximum_binary_gain','minimum_gain'),
        'symmetric_gain_loss_from_best_binary': ('maximum_binary_gain','symmetric_gain'),
        'symmetric_gain_above_worst_channel': ('symmetric_gain','minimum_gain'),
        'erasure_gain_above_best_binary': ('maximum_finite_alphabet_gain','maximum_binary_gain')}
    maxima = {}
    for name, (upper,lower) in bounds.items():
        gap,d = max((values(d)[upper]-values(d)[lower], -d) for d in points)
        maxima[name] = {'gain_gap_kwh':gap, **values(-d)}
    return [values(Q(d)) for d in separations], maxima


def run(pin, protocol):
    source = record.parent()
    curves = {arm: posterior_pieces(source,arm) for arm in record.ARMS}
    base = {}
    expected = {}
    for arm, pieces in curves.items():
        warm, cold = at(pieces[0][2:],Q(0)), at(pieces[-1][2:],Q(1))
        for branch,value in [('heating-warm',warm),('heating-cold',cold)]:
            status = next(row for row in source['source_branch_oracle_roles'] if row['arm']==arm and row['grid_limit_kw']==4 and row['branch']==branch)
            record.need(status['status']=='REUSED_ATTAINING_ORACLE' and record.numeric(status['optimum_import_kwh'])==value, 'individual singleton support equality')
        half = next(at(r[2:],HALF) for r in pieces if r[0]<=HALF<=r[1])
        base[arm] = {'unconditional_import_kwh':half, 'perfect_import_kwh':(warm+cold)/2,
            'warm_only_import_kwh':warm,'cold_only_import_kwh':cold}
        expected[arm] = frontier(hinges(pieces))
    c,l = (curves[arm] for arm in record.ARMS)
    differences = {(lb-cb,ls-cs) for (a,b,cb,cs),(i,j,lb,ls) in zip(c,l,strict=True) if (a,b)==(i,j)}
    record.need(all(r[:2]==s[:2] for r,s in zip(c,l,strict=True)) and len(differences)==1 and expected[record.ARMS[0]]==expected[record.ARMS[1]], 'complete affine battery difference')
    offset,slope = differences.pop()
    rows = expected[record.ARMS[0]]
    full = base[record.ARMS[0]]['unconditional_import_kwh']-base[record.ARMS[0]]['perfect_import_kwh']
    values, maxima = compare(rows,protocol['report_separations'],full)
    return {**record.header(pin,protocol,source),'posterior_pieces':curves,'basis_imports_kwh':base,
        'closed_frontier':rows,'report_values':values,'largest_gaps':maxima,'perfect_information_gain_kwh':full,
        'any_finite_alphabet_sharp_lower_is_binary_minimum':True,'any_finite_alphabet_sharp_upper_is_erasure':True,
        'lattice_minus_continuous_posterior_affine_kwh':[offset,slope], 'lattice_minus_continuous_half_prior_kwh':offset+slope/2,
        'counts':{'source_intervals':59,'active_pieces_per_battery':7,'source_branch_oracles':8,'frontier_intervals':len(rows),'report_rows':len(values)}}
