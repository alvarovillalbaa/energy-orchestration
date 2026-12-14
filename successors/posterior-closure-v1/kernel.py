"""Unchanged full-support terminal product and an explicit stopping contract."""
from fractions import Fraction as Q


def weighted(cold, warm, p, value):
    if not 0 <= p <= 1:
        raise ValueError('posterior in[0,1]')
    a, ga = cold
    b, gb = warm
    functions = []
    for left, right in zip(a, b, strict=True):
        candidates = []
        for lo, hi, m, c in left:
            for low, high, n, d in right:
                x, y = max(lo, low), min(hi, high)
                if x <= y:
                    candidates.append((x, y, p*m+(1-p)*n, p*c+(1-p)*d))
        functions.append(value.envelope(candidates))
    grids = [tuple(None if x is None or y is None else p*x+(1-p)*y for x, y in zip(left, right, strict=True))
        for left, right in zip(ga, gb, strict=True)]
    return functions, grids


def stop(candidate, new_queries, used_bytes, settings):
    if candidate is None:
        return 'EXACT_COMPLETE_POSTERIOR'
    if new_queries >= settings['maximum_additional_oracles']:
        return 'ADDITIONAL_QUERY_CAP'
    if used_bytes+settings['single_compressed_pool_cap'] > settings['new_compressed_pool_cap']:
        return 'NEW_POOL_BYTE_RESERVE'
    return None
