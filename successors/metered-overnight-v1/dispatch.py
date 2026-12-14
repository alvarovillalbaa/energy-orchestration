"""Exact domination at fixed hit counts and two rules using observed net flow."""

from fractions import Fraction as Q

from source import need


def flows(day, target, power, eta):
    supply = tuple(min(power, max(Q(0), -n))*eta for n in day.net)
    mandatory = tuple(max(Q(0), n-target)/eta for n in day.net)
    return supply, mandatory


def day_map(supply, withdrawal, capacity, output_limit):
    """For admitted inputs x, maximum next stock is min(x+shift, ceiling)."""
    floor = shift = Q(0)
    ceiling = capacity
    for charge, take in zip(supply, withdrawal, strict=True):
        if take > min(output_limit, ceiling):
            return None
        floor = max(floor, take-shift) if take else floor
        if floor > capacity:
            return None
        shift += charge-take
        ceiling = min(capacity, ceiling+charge)-take
    return floor, shift, ceiling


def backwards_path(supply, withdrawal, capacity):
    states = [Q(0)]*(len(supply)+1)
    for i in reversed(range(len(supply))):
        states[i] = max(Q(0), states[i+1]+withdrawal[i]-supply[i])
    need(states[0] == states[-1] == 0 and max(states) <= capacity, 'zero-boundary feasibility')
    return states


def optimum(spell, capacity, power, eta, factor, preserve=False):
    alive = {0: Q(0)}
    links = []
    data = [flows(day, day.peak*factor, power, eta) for day in spell]
    zeros = (Q(0),)*len(spell[0].net)
    for day,(charge, take) in zip(spell, data, strict=True):
        next_states, selected = {}, {}
        must_hit = preserve and day.peak > 0 and day.daily_capacity is not None and day.daily_capacity <= capacity
        choices = []
        if not must_hit:
            choices.append((False, day_map(charge, zeros, capacity, power/eta)))
        if day.peak > 0:
            choices.append((True, day_map(charge, take, capacity, power/eta)))
        for hit, transition in choices:
            if transition is None:
                continue
            floor, shift, ceiling = transition
            for count, old in alive.items():
                if old < floor:
                    continue
                final = min(ceiling, old+shift)
                key = count+hit
                if key not in next_states or final > next_states[key]:
                    next_states[key] = final
                    selected[key] = count, hit
        need(next_states, 'daily-empty witnesses make the protected requirements jointly feasible')
        links.append(selected)
        alive = next_states

    n = max(alive)
    chosen = []
    for trace in reversed(links):
        n, hit = trace[n]
        chosen.append(hit)
    chosen.reverse()
    flat_supply, flat_use = [], []
    for hit,(supply,use) in zip(chosen, data, strict=True):
        flat_supply.extend(supply)
        flat_use.extend(use if hit else zeros)
    path = backwards_path(flat_supply, flat_use, capacity)
    return {'hits': max(alive), 'chosen_days': chosen, 'states_kWh': path}


def rules(spell, capacity, power, eta, factor, initial_threshold, self_consumption):
    state = Q(0)
    threshold = initial_threshold
    peak_hits = 0
    statuses = []
    charge_limits, withdrawals = [], []
    for day in spell:
        peak = Q(0)
        for net in day.net:
            if net < 0:
                amount = min(capacity-state,min(power,-net)*eta)
                state += amount
                charge_limits.append(amount)
                withdrawals.append(Q(0))
            else:
                need_at_hour = net if self_consumption else max(Q(0), net-threshold)
                reduction = min(need_at_hour, power, state*eta)
                state -= reduction/eta
                peak = max(peak, net-reduction)
                charge_limits.append(Q(0))
                withdrawals.append(reduction/eta)
        hit = day.peak > 0 and peak <= factor*day.peak
        peak_hits += hit
        statuses.append([peak, state, hit])
        threshold = factor*day.peak
    backwards_path(charge_limits, withdrawals, capacity)
    return {'hits': peak_hits, 'state_at_end_before_trimming_kWh': state, 'daily': statuses}
