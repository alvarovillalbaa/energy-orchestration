"""Daily threshold feasibility and exact ledger checks."""

from fractions import Fraction as Q
from math import ceil
from typing import NamedTuple

from frontier import ZERO, increment, session


class Session(NamedTuple):
    start: int
    stop: int
    energy: Q
    rate: Q


def infer_sessions(ev, extension):
    starts = [h for h, x in enumerate(ev) if x > 0 and (h == 0 or ev[h - 1] == 0)]
    ends = [h + 1 for h, x in enumerate(ev) if x > 0 and (h + 1 == len(ev) or ev[h + 1] == 0)]
    return [Session(a, min(b + extension, c), sum(ev[a:b]), max(ev[a:b]))
            for a, b, c in zip(starts, ends, [*starts[1:], len(ev)][:len(starts)], strict=True)]


def traverse(background, sessions, cap, capacity, rate, eta, reverse=False, witness=False):
    if reverse and witness:
        raise ValueError("reverse traversal tests required stock")
    if reverse:
        n = len(background)
        background = background[::-1]
        sessions = [Session(n - w.stop, n - w.start, w.energy, w.rate) for w in reversed(sessions)]
    active = {w.start: w for w in sessions}
    stock, h = capacity if reverse else ZERO, 0
    command = [ZERO] * len(background)
    while h < len(background):
        if h in active:
            w = active[h]
            stock, assigned = session(background[h:w.stop], w.energy, w.rate, stock,
                                      cap, capacity, rate, eta, witness)
            if stock is None:
                return False, None
            if witness:
                command[h:w.stop] = assigned
            h = w.stop
        else:
            net = background[h]
            if net - cap > rate:
                return False, None
            stock = min(capacity, stock + increment(net, cap, rate, eta))
            if stock < 0:
                return False, None
            h += 1
    return (stock == capacity if reverse else True), command if witness else None


def ledger(background, windows, command, cap, capacity, rate, eta):
    unserved = list(command)
    for w in windows:
        assigned = unserved[w.start:w.stop]
        if not all(0 <= e <= w.rate for e in assigned) or sum(assigned) != w.energy:
            raise ValueError("exact EV energy and rate witness")
        unserved[w.start:w.stop] = [ZERO] * (w.stop - w.start)
    if any(unserved):
        raise ValueError("zero EV charge outside connection windows")
    stock = ZERO
    stocks, charge, discharge, imports = [stock], [], [], []
    for load, ev in zip(background, command, strict=True):
        net = load + ev
        put = min(rate, max(ZERO, -net), (capacity - stock) / eta)
        take = max(ZERO, net - cap)
        stock += put * eta - take / eta
        bus = net + put - take
        imported = max(ZERO, bus)
        if put * take or take > rate or not 0 <= stock <= capacity or imported > cap:
            raise ValueError("physical battery, source and peak witness")
        charge.append(put)
        discharge.append(take)
        stocks.append(stock)
        imports.append(imported)
    losses = sum(charge) * (1 - eta) + sum(discharge) * (1 / eta - 1)
    if sum(charge) - sum(discharge) != stock + losses:
        raise ValueError("exact battery energy ledger")
    return {"ev_kWh": command, "charge_kWh": charge, "discharge_kWh": discharge, "stock_kWh": stocks,
            "peak_kW": max(imports), "import_kWh": sum(imports), "conversion_loss_kWh": losses}


def bracket(background, windows, physical, best_fixed, background_bound, threshold, scale):
    low, high = -1, ceil(best_fixed * scale)
    args = (background, windows)
    while high - low > 1:
        middle = (low + high) // 2
        ok, _ = traverse(*args, Q(middle, scale), *physical)
        if ok:
            high = middle
        else:
            low = middle
    upper = min(Q(high, scale), best_fixed)
    lower = max(Q(low, scale), background_bound, ZERO)
    possible, command = traverse(*args, upper, *physical, witness=True)
    if not possible or not traverse(*args, upper, *physical, reverse=True)[0]:
        raise ValueError("attainable upper peak must pass both directions")
    if low >= 0 and any(traverse(*args, Q(low, scale), *physical, reverse=rev)[0] for rev in (False, True)):
        raise ValueError("infeasible predecessor must fail in both directions")
    attained = ledger(*args, command, upper, *physical)
    goal = traverse(*args, threshold, *physical)[0]
    if goal != traverse(*args, threshold, *physical, reverse=True)[0]:
        raise ValueError("exact target decision must agree in both directions")
    top = attained["peak_kW"]
    if not 0 <= lower <= top <= upper or top - lower > Q(1, scale) or (best_fixed <= threshold and not goal):
        raise ValueError("matched exact bounds and target dominance")
    return {"lower_kW": lower, "attained_upper_kW": top,
            "infeasible_grid_W": low if low >= 0 else None,
            "target_met": goal, "witness": attained}
