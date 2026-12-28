"""As-of control with an exact one-watt forecast cap and two actuation modes."""

from fractions import Fraction as Q
from math import ceil
from statistics import median
from typing import NamedTuple


ZERO = Q(0)


class Active(NamedTuple):
    hours: int
    remaining: Q
    rate: Q


def profile(history):
    if not history:
        return None
    return [median(values) for values in zip(*history, strict=True)]


def forecast(known_profile, completed, hours):
    if known_profile is not None:
        return known_profile[len(completed):]
    last = completed[-1] if completed else ZERO
    return [last] * (hours - len(completed))


def clock(card, event):
    slots = range(card.start, card.stop)
    outside = [i for i in slots if i not in event]
    inside = [i for i in slots if i in event]
    outside_energy = min(card.energy, len(outside) * card.rate)
    return {i: share / len(group)
            for group, share in ((outside, outside_energy), (inside, card.energy - outside_energy))
            for i in group}


def actions(net, stock, target, physical):
    capacity, rate, eta = physical
    if net < 0:
        return min(-net, rate, (capacity - stock) / eta), ZERO
    return ZERO, min(max(ZERO, net - target), rate, stock * eta)


def settle(net, forecast_net, stock, target, physical, mode):
    if mode == "tracking":
        put, take = actions(net, stock, target, physical)
    elif mode == "scheduled":
        request_put, request_take = actions(forecast_net, stock, target, physical)
        put = min(request_put, max(ZERO, -net))
        take = min(request_take, max(ZERO, net))
    else:
        raise ValueError("registered battery actuation")
    eta = physical[2]
    return put, take, stock + eta * put - take / eta, max(ZERO, net + put - take)


def forward(net, active, stock, cap, physical, solver, witness=False):
    capacity, rate, eta = physical
    stop = active.hours if active else 0
    planned = []
    if active:
        stock, planned = solver(net[:stop], active.remaining, active.rate, stock, cap, *physical, witness)
        if stock is None:
            return False, None
    for load in net[stop:]:
        needed = max(ZERO, load - cap)
        if needed > rate or needed > eta * stock:
            return False, None
        stock = min(capacity, stock + eta * min(rate, max(ZERO, -load)) - needed / eta)
    return True, planned


def reverse(net, active, stock, cap, physical, solver):
    capacity, rate, eta = physical
    head = active.hours if active else 0
    spare = capacity
    for load in reversed(net[head:]):
        if load - cap > rate:
            return False
        delta = min(rate, -load) * eta if load < 0 else -max(ZERO, load - cap) / eta
        spare = min(capacity, spare + delta)
        if spare < 0:
            return False
    if active:
        spare, _ = solver(net[:head][::-1], active.remaining, active.rate, spare, cap, *physical, False)
    return spare is not None and spare >= capacity - stock


def plan(estimate, fixed, active, stock, peak, physical, grid, solver):
    net = [b + e for b, e in zip(estimate, fixed, strict=True)]
    upper_rate = active.rate if active else ZERO
    low, high = ceil(peak / grid) - 1, ceil(max(peak, max(net) + upper_rate) / grid)
    while high - low > 1:
        trial = (low + high) // 2
        if forward(net, active, stock, trial * grid, physical, solver)[0]:
            high = trial
        else:
            low = trial
    cap = high * grid
    ok, planned = forward(net, active, stock, cap, physical, solver, witness=True)
    if not ok or not reverse(net, active, stock, cap, physical, solver):
        raise ValueError("selected forecast cap must be feasible")
    below = cap - grid
    if below >= peak and reverse(net, active, stock, below, physical, solver):
        raise ValueError("forecast cap predecessor still feasible")
    return cap, planned[0] if active else fixed[0]


def rollout(background, releases, forecasts, event, physical, grid, solver, joint, mode):
    capacity, rate, eta = physical
    stock = peak = ZERO
    day = []
    current, remaining, scheduled = None, ZERO, {}
    completed_cards = 0
    for h, estimated in enumerate(forecasts):
        if h in releases:
            if current is not None:
                raise ValueError("disjoint EV cards")
            current = releases[h]
            remaining = current.energy
            scheduled = {} if joint else clock(current, event)
        active = Active(current.stop - h, remaining, current.rate) if current and joint and remaining else None
        fixed = [scheduled.get(k, ZERO) for k in range(h, h + len(estimated))]
        cap, ev = plan(estimated, fixed, active, stock, peak, physical, grid, solver)
        if current:
            required = max(ZERO, remaining - current.rate * (current.stop - h - 1))
            if not required <= ev <= min(remaining, current.rate):
                raise ValueError("issued EV action must preserve service")
            remaining -= ev
            if h + 1 == current.stop:
                if remaining:
                    raise ValueError("unfulfilled EV service")
                current, scheduled = None, {}
                completed_cards += 1
        elif ev:
            raise ValueError("EV charging without a released card")
        net = background[h] + ev
        put, take, end, imported = settle(net, estimated[0] + ev, stock, cap, physical, mode)
        if (put * take or not 0 <= put <= min(rate, max(ZERO, -net))
                or not 0 <= take <= min(rate, max(ZERO, net)) or not 0 <= end <= capacity):
            raise ValueError("physical execution ledger")
        day.append({"cap_kW": cap, "ev_kWh": ev, "stock_before_kWh": stock, "stock_after_kWh": end,
                    "charge_kWh": put, "discharge_kWh": take, "import_kWh": imported})
        peak, stock = max(peak, imported), end
    charge = sum(x["charge_kWh"] for x in day)
    discharge = sum(x["discharge_kWh"] for x in day)
    losses = charge * (1 - eta) + discharge * (1 / eta - 1)
    if completed_cards != len(releases) or charge - discharge != stock + losses:
        raise ValueError("exact daily service and energy balance")
    return {"hours": day, "peak_kW": peak, "import_kWh": sum(x["import_kWh"] for x in day),
            "charged_kWh": charge, "discharged_kWh": discharge,
            "terminal_stock_kWh": stock, "conversion_loss_kWh": losses}
