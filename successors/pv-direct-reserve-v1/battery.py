"""Exact charge/discharge and stock-reserve requirements over thirty bins."""

from fractions import Fraction
from itertools import accumulate

from inputs import require


TICKS_PER_WH = 32_400_000
COMPONENTS = ("charge_mW", "discharge_mW", "initial_ticks", "headroom_ticks")


def observed(window):
    net = [sample - window.anchor for sample in window.target]
    prefixes = list(accumulate((e * (81 if e >= 0 else 100) for e in net), initial=0))
    low, high = min(prefixes), max(prefixes)
    charge, discharge = max(0, max(net)), max(0, -min(net))
    capacity = high - low
    stock = -low
    for g in window.target:
        incoming = max(0, g - window.anchor)
        outgoing = max(0, window.anchor - g)
        require(incoming <= charge and outgoing <= discharge, "bus limits from separate directional extrema")
        stock += 81 * incoming - 100 * outgoing
        require(0 <= stock <= capacity, "attaining inventory profile")
    require(stock == prefixes[-1] - low, "independent terminal inventory")
    return (charge, discharge, -low, high), max(0, -prefixes[-1])


def physical_limits(anchor, cap):
    room = cap - anchor
    return room, anchor, 30 * 100 * anchor, 30 * 81 * room


def propagate(anchor, cap, template, scale):
    # Work in an exact common denominator for all bins and all reserves.
    numerator, denominator = scale.numerator, scale.denominator
    charge = [min((cap - anchor) * denominator, numerator * w) for w in template[1]]
    discharge = [min(anchor * denominator, numerator * w) for w in template[0]]
    return tuple(
        Fraction(x, denominator) for x in
        (max(charge), max(discharge), 100 * sum(discharge), 81 * sum(charge))
    )


def direct_rectangle(examples):
    """Attaining componentwise minimum fixed budget at full calibration coverage."""
    bindings = [
        max(examples, key=lambda case: case[1][i]) for i in range(len(COMPONENTS))
    ]
    values = tuple(item[1][i] for i, item in enumerate(bindings))
    return values, {
        name: {"value": values[i], "day": item[0].day, "second": item[0].second}
        for i, (name, item) in enumerate(zip(COMPONENTS, bindings, strict=True))
    }


def capped(budget, anchor, cap):
    return tuple(min(q, b) for q, b in zip(budget, physical_limits(anchor, cap), strict=True))
