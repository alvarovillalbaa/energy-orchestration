"""Fit centered PV shapes and compile exact bounded delivery targets."""

from fractions import Fraction as Q

GROUPS = 6
SIZE = 5
HORIZON = GROUPS * SIZE


def centered(block):
    total = sum(block)
    return [GROUPS * sum(block[i:i + SIZE]) - total for i in range(0, HORIZON, SIZE)]


def features(past):
    total = sum(past)
    return centered(past) + [HORIZON * past[-1] - total, total, HORIZON * (max(past) - min(past))]


def solve(gram, rhs):
    """Solve multiple exact symmetric positive-definite ridge systems."""
    n = len(gram)
    matrix = [list(map(Q, row + b)) for row, b in zip(gram, rhs, strict=True)]
    for j in range(n):
        pivot = matrix[j][j]
        matrix[j] = [x / pivot for x in matrix[j]]
        for k, row in enumerate(matrix):
            if k != j and row[j]:
                multiplier = row[j]
                matrix[k] = [u - multiplier * v for u, v in zip(row, matrix[j], strict=True)]
    return [r[n:] for r in matrix]


def fit(rows, ridge_mW, scale):
    sample = [(hour, features(past), centered(target)) for hour, past, target in rows]
    if not sample:
        raise ValueError('at least one complete fitting window required')
    n = len(sample[0][1])
    counts = [0] * 24
    totals = [[0] * GROUPS for _ in counts]
    hourly_features = [[0] * n for _ in counts]
    gram = [[0] * n for _ in range(n)]
    cross = [[0] * GROUPS for _ in range(n)]
    for hour, x, y in sample:
        counts[hour] += 1
        for j, target in enumerate(y):
            totals[hour][j] += target
        for i, v in enumerate(x):
            hourly_features[hour][i] += v
            for j, w in enumerate(x):
                gram[i][j] += v * w
            for j, w in enumerate(y):
                cross[i][j] += v * w
    penalty = len(sample) * (HORIZON * ridge_mW) ** 2
    for i in range(n):
        gram[i][i] += penalty
    clock = [[Q(v, k) if k else Q(0) for v in row] for row, k in zip(totals, counts, strict=True)]
    adjusted = [
        [cross[i][j] - sum(w[i] * c[j] for w, c in zip(hourly_features, clock, strict=True))
         for j in range(GROUPS)]
        for i in range(n)
    ]
    coefficients = {'clock': clock, 'history': solve(gram, cross), 'combined': solve(gram, adjusted)}
    return {'counts_by_hour': counts,
            **{key: [[round(v * scale) for v in row] for row in m] for key, m in coefficients.items()}}


def raw_shapes(past, hour, model):
    x = features(past)
    clock = model['clock'][hour]
    history = [sum(v * beta for v, beta in zip(x, b, strict=True)) for b in zip(*model['history'], strict=True)]
    combined = [y + sum(v * beta for v, beta in zip(x, b, strict=True))
                for y, b in zip(clock, zip(*model['combined'], strict=True), strict=True)]
    return {'clock': clock, 'history': history, 'combined': combined}


def limit_shape(base, maximum, raw, unit):
    """Shrink toward the mean and round while preserving zero sum."""
    centered_raw = [GROUPS * v - sum(raw) for v in raw]
    low, high = -min(centered_raw), max(centered_raw)
    if high == 0:
        return (base,) * GROUPS
    factor = min(unit, Q(base, low), Q(maximum - base, high))
    parts = [divmod(v * factor.numerator, factor.denominator) for v in centered_raw]
    levels = [base + q for q, _ in parts]
    missing = GROUPS * base - sum(levels)
    order = sorted(range(GROUPS), key=lambda i: (-parts[i][1], i))
    for i in order[:missing]:
        levels[i] += 1
    if sum(levels) != GROUPS * base or min(levels) < 0 or max(levels) > maximum:
        raise ValueError('balanced, bounded group request')
    return tuple(levels)


def requests(arms, past, hour, cap_mW, scale, coefficient_scale, quiet_spread, model):
    # One group-lattice unit equals one hundred of the base dispatch ticks.
    grid = scale // 100
    base = sum(past) * grid // HORIZON
    if base == 0:
        return dict.fromkeys(arms, (0,) * GROUPS)
    raw = raw_shapes(past, hour, model)
    result = {'flat': (base * 100,) * GROUPS}
    for arm in arms:
        if arm == 'flat':
            continue
        family, *label = arm.split('_')
        if 'quiet' in label and max(past) - min(past) > quiet_spread:
            result[arm] = result['flat']
            continue
        attenuation = 2 if 'half' in label else 1
        unit = Q(grid, GROUPS * HORIZON * coefficient_scale * attenuation)
        result[arm] = tuple(v * 100 for v in limit_shape(base, cap_mW * grid, raw[family], unit))
    return result
