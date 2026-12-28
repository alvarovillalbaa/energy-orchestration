"""Exact equal-volume shapes and modeled AC service at ten-second resolution."""

from fractions import Fraction as Q
from itertools import pairwise
from math import lcm


BINS = 30
# A tick is a rational part of the energy of one mW sustained for ten seconds.
# The shared grid admits every ramp slope, blend and 81% charge increment exactly.
SCALE = 100 * 4 * lcm(30, 15 * 30, 30 * 29)
WH = 360_000 * SCALE


def require(ok, message):
    if not ok:
        raise ValueError(message)


def shape(history, arm, cap):
    require(len(history) == BINS and 0 <= min(history) <= max(history) <= cap,
            'bounded, complete, past-only generation')
    total = sum(history) * SCALE
    mean = total // BINS
    if arm == 'flat':
        return (mean,) * BINS
    family, weight = arm.split('_', 1)
    mix = Q(weight.replace('_', '/'))
    if family == 'replay':
        variations = [h * SCALE - mean for h in history]
    elif family == 'ramp':
        raw = (sum(history[15:]) - sum(history[:15])) * (SCALE // 450)
        limit = min(mean, cap * SCALE - mean) // 29
        step = max(-limit, min(raw, limit))
        variations = [(2 * i - 29) * step for i in range(BINS)]
    else:
        raise ValueError(f'Unknown target shape: {family}')
    requests = tuple(mean + v * mix.numerator // mix.denominator for v in variations)
    require(sum(requests) == total and 0 <= min(requests) <= max(requests) <= cap * SCALE
            and all(x % 100 == 0 for x in requests), 'exact same AC request and supported units')
    return requests


def next_bounds(service, potential, gen, wanted, cap, limit):
    """Monotone upper updates for service and service plus deliverable stock."""
    next_service = min(service + wanted, service + gen + limit, potential + gen)
    next_potential = min(service + wanted + cap,
                         potential + min(gen, wanted) + 81 * min(limit, max(0, gen - wanted)) // 100)
    return next_service, next_potential


def dispatch(windows, arm, capacity, limit, cap, opening, previous_target):
    stock = opening
    served = scheduled = generated = direct = discharge = intake81 = spill81 = 0
    variation = maximum_jump = 0
    upper_service, upper_potential = 0, opening
    for window in windows:
        requests = shape(window.past, arm, cap)
        if previous_target is not None:
            variation += abs(requests[0] - previous_target)
            maximum_jump = max(maximum_jump, abs(requests[0] - previous_target))
        changes = [abs(b - a) for a, b in pairwise(requests)]
        variation += sum(changes)
        maximum_jump = max(maximum_jump, *changes)
        previous_target = requests[-1]
        for supplied, want in zip(window.target, requests, strict=True):
            gen = supplied * SCALE
            local = min(gen, want)
            surplus = gen - local
            extra = min(stock, limit, want - local)
            gain = min(capacity - stock, 81 * (min(surplus, limit) // 100))
            stock += gain - extra
            served += local + extra
            scheduled += want
            generated += gen
            direct += local
            discharge += extra
            intake81 += 100 * gain
            spill81 += 81 * surplus - 100 * gain
            upper_service, upper_potential = next_bounds(
                upper_service, upper_potential, gen, want, capacity, limit)
            require(served == upper_service and served + stock == upper_potential,
                    'dispatch independently attains both upper potentials')
    loss81 = (intake81 - 81 * (stock - opening + discharge))
    require(served == direct + discharge and 0 <= stock <= capacity
            and (generated - served) * 81 == (stock - opening) * 81 + loss81 + spill81,
            'exact AC and stock ledger')
    return {
        'request_Wh': Q(scheduled, WH), 'served_Wh': Q(served, WH),
        'direct_Wh': Q(direct, WH), 'battery_output_Wh': Q(discharge, WH),
        'curtailed_Wh': Q(spill81, 81 * WH), 'conversion_loss_Wh': Q(loss81, 81 * WH),
        'opening_Wh': Q(opening, WH), 'ending_Wh': Q(stock, WH),
        'schedule_total_variation_W': Q(variation, SCALE * 1000),
        'schedule_maximum_jump_W': Q(maximum_jump, SCALE * 1000),
    }, stock, previous_target


def relaxed(segments, cap, limit):
    """Aggregate each window and relax when its generation and requests are due."""
    service = potential = 0
    bounds = []
    for seg in segments:
        if not seg.linked:
            potential = service
        for w in seg.windows:
            service, potential = next_bounds(service, potential, sum(w.target) * SCALE,
                                             sum(w.past) * SCALE, cap, BINS * limit)
        bounds.append((Q(service, WH), Q(potential, WH)))
    return bounds
