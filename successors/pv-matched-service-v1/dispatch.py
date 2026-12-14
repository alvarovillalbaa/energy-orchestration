"""Exact AC service and a two-potential certificate for every bin."""

from fractions import Fraction as Q
from math import lcm


def require(condition, label):
    if not condition:
        raise ValueError(label)


def energy_matched(reference, levels):
    """Rescale whole equal-duration windows, including an all-zero chain."""
    target = sum(reference)
    original = sum(levels)
    require(original > 0 or target == 0, "positive request has no scale witness")
    factor = Q(target, original) if original else Q(1)
    return factor, [factor * s for s in levels]


def score(windows, targets, capacity_wh, power_w):
    # A tick is a rational fraction of one bus mW sustained for ten seconds.
    # Multiplying the common power denominator by 100 keeps 81% charging exact.
    tick = 100 * lcm(*(s.denominator for s in targets))
    wh_ticks = 360_000 * tick
    capacity = capacity_wh * wh_ticks * 9 // 10
    limit = power_w * 1000 * tick
    stock = served = direct = scheduled = supply = discharge = charge81 = spill81 = 0
    bound_service = bound_potential = 0
    steps = 0
    for samples, target in zip(windows, targets, strict=True):
        wanted = target.numerator * (tick // target.denominator)
        for reading in samples:
            gen = reading * tick
            old_stock = stock
            local = min(wanted, gen)
            if gen >= wanted:
                gain = min(capacity - stock, 81 * (min(limit, gen - wanted) // 100))
                intake81 = 100 * gain
                out = 0
                stock += gain
            else:
                out = min(wanted - gen, limit, stock)
                intake81 = 0
                stock -= out
            delivered = local + out
            spill = 81 * (gen + out - delivered) - intake81
            require(0 <= stock <= capacity and 0 <= delivered <= wanted and spill >= 0
                    and 0 <= out <= limit and 0 <= intake81 <= 81 * limit
                    and 100 * (stock - old_stock + out) == intake81, "local bus, power and stock feasibility")
            scheduled += wanted
            served += delivered
            direct += local
            supply += gen
            charge81 += intake81
            discharge += out
            spill81 += spill

            # Independently propagate upper bounds on all feasible controllers.
            next_service = min(bound_service + wanted, bound_service + gen + limit, bound_potential + gen)
            next_potential = min(bound_service + wanted + capacity,
                                 bound_potential + min(gen, wanted)
                                 + (81 * min(limit, max(0, gen - wanted))) // 100)
            require(served == next_service and served + stock == next_potential, "attained double upper bound")
            bound_service, bound_potential = next_service, next_potential
            steps += 1

    intake = Q(charge81, 81 * wh_ticks)
    output = Q(discharge, wh_ticks)
    spilled = Q(spill81, 81 * wh_ticks)
    terminal = Q(stock * 10, wh_ticks * 9)
    loss = intake / 10 + output / 9
    require(served == direct + discharge and Q(supply - served, wh_ticks) == spilled + terminal + loss,
            "aggregate AC balance closes on curtailment, internal stock and both conversion losses")
    return {
        "certified_bins": steps, "scheduled_Wh": Q(scheduled, wh_ticks),
        "served_Wh": Q(served, wh_ticks), "unmet_Wh": Q(scheduled - served, wh_ticks),
        "direct_Wh": Q(direct, wh_ticks), "battery_output_Wh": output,
        "spill_Wh": spilled, "loss_Wh": loss, "terminal_stock_Wh": terminal,
    }
