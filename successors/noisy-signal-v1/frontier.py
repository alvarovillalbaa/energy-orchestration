"""Exact chord/policy covers for the full-support posterior value function."""
from fractions import Fraction as Q
import record


def cover(oracles, policies, arm):
    points = sorted((Q(o['cold_weight']), Q(o['values'][arm])) for o in oracles)
    assert points[0][0] == 0 and points[-1][0] == 1 and len(set(p for p, v in points)) == len(points)
    choices = [p for p in policies if p['arm'] == arm]
    assert choices
    knots = {x for x, y in points}
    for i, a in enumerate(choices):
        c, w = map(Q, a['branch_cost_kwh'])
        for b in choices[i + 1:]:
            d, z = map(Q, b['branch_cost_kwh'])
            denominator = c - w - d + z
            if denominator:
                x = (z - w) / denominator
                if 0 < x < 1:
                    knots.add(x)
    rows = []
    for a, b in zip(sorted(knots), sorted(knots)[1:]):
        middle = (a + b) / 2
        x, y = max((x, y) for x, y in points if x <= middle)
        z, w = min((x, y) for x, y in points if x >= middle)
        slope = (w - y) / (z - x)
        intercept = y - slope * x
        policy = min(choices, key=lambda p: (record.line(p, middle), p['policy_id']))
        cold, warm = map(Q, policy['branch_cost_kwh'])
        gaps = [(cold - warm - slope) * p + warm - intercept for p in [a, b]]
        assert min(gaps) >= 0
        rows.append({'arm': arm, 'left': a, 'right': b, 'lower_slope': slope, 'lower_intercept': intercept,
            'upper_slope': cold - warm, 'upper_intercept': warm, 'upper_policy_id': policy['policy_id'],
            'maximum_gap_kwh': max(gaps), 'status': 'EXACT_FULL_SUPPORT_VALUE' if max(gaps) == 0 else 'POSITIVE_CERTIFIED_GAP'})
    return rows


def next_weight(covers):
    options = []
    for row in covers:
        for p in [row['left'], row['right']]:
            gap = (row['upper_slope'] - row['lower_slope']) * p + row['upper_intercept'] - row['lower_intercept']
            if gap > 0:
                options.append((gap, -p, -record.ARMS.index(row['arm']), p))
    return max(options)[3] if options else None


def at(covers, arm, p):
    selected = [r for r in covers if r['arm'] == arm and r['left'] <= p <= r['right']]
    assert selected
    lo = max(r['lower_slope'] * p + r['lower_intercept'] for r in selected)
    hi = min(r['upper_slope'] * p + r['upper_intercept'] for r in selected)
    return lo, hi


def channel(rho):
    rho = Q(rho)
    if not Q(1, 2) <= rho <= 1:
        raise ValueError('symmetric signal reliability in[1/2,1]required')
    return [{'signal': s, 'branch': b, 'joint_mass': (rho if s == b else 1 - rho) / 2,
        'posterior_cold': rho if s == 0 else 1 - rho} for s in [0, 1] for b in [0, 1]]


def summaries(covers, reliabilities, parent_oracle):
    rows = []
    for rho in map(Q, reliabilities):
        for grid in [4, 2]:
            for arm in record.ARMS:
                if grid == 2:
                    interval, status = None, 'INFEASIBLE_POSITIVE_SUPPORT'
                elif rho == 1:
                    value = sum(parent_oracle[arm]) / 2
                    interval, status = [value, value], 'PERFECT_SIGNAL_SUPPORT_REDUCED'
                else:
                    bounds = [at(covers, arm, p) for p in [rho, 1 - rho]]
                    interval = [sum(v[i] for v in bounds) / 2 for i in [0, 1]]
                    status = 'EXACT_NOISY_SIGNAL_VALUE' if interval[0] == interval[1] else 'BOUNDED_NOISY_SIGNAL_VALUE'
                rows.append({'reliability': rho, 'grid_limit_kw': grid, 'arm': arm, 'status': status, 'expected_import_kwh_interval': interval})
    return rows
