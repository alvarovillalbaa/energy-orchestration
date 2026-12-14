"""Relay an exact stock state and supporting slope across observed cuts."""

from fractions import Fraction as Q
from math import lcm

from chronology import require


def segment(tape, efficiency, opening):
    q, p = efficiency.denominator, efficiency.numerator
    initial, initial_slope = opening
    scale = lcm(tape.wh_scale, initial.denominator, initial_slope.denominator)
    factor = scale // tape.wh_scale
    capacity = tape.capacity * factor * q
    start = int(initial * scale * q)
    served = slope = 0
    potential, potential_slope = start, int(initial_slope * scale)
    for flow in tape.transfers:
        magnitude = flow * factor
        if flow > 0:
            potential, potential_slope = min((served + capacity, slope),
                                             (potential + p * magnitude, potential_slope + magnitude))
        else:
            served, slope = min((served - q * magnitude, slope), (potential, potential_slope))
    stock = start
    delivered = 0
    for flow in tape.transfers:
        if flow > 0:
            stock = min(capacity, stock + flow * factor * p)
        else:
            drain = min(stock, -flow * factor * q)
            delivered += drain
            stock -= drain
    require(served == delivered and potential == served + stock and 0 <= stock <= capacity,
            "independent exact segment service and stock witness")
    direct = Q(tape.direct, tape.wh_scale)
    return direct + Q(served, scale * q), Q(slope, scale), (Q(stock, scale * q), Q(potential_slope - slope, scale))
