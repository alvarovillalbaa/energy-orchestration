"""Sharp export-cap bounds from nominal-interval directional energies."""

from fractions import Fraction as Q


def energy_bounds(imported, exported, hours, export_limit, import_limit, cap, exclusive):
    import_time = imported / import_limit
    export_time = exported / export_limit
    available = hours - import_time if exclusive else hours
    if import_time > hours or export_time > available:
        return None
    return min(exported, cap * export_time), min(exported, cap * available)


def estimate_location(estimate, interval):
    lo, hi = interval
    if estimate < lo:
        return "below", lo - estimate
    if estimate > hi:
        return "above", estimate - hi
    return "inside", Q(0)
