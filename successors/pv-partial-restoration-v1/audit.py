"""Check all commitments against a reverse-time terminal-stock envelope."""

from datetime import date, timedelta
from fractions import Fraction as Q
from functools import cache
import json
import sys

from run import HERE, PARENT, bind, digest, load, require


def backward(tape, level, scale, gate, capacity, eta):
    need = suffix = 0
    terminal_cap = capacity
    for supply, base, count in reversed(tape):
        if count != 1:
            raise ValueError("ten-second source resolution required")
        deficit = base * level - supply * scale
        if deficit > gate:
            return None
        movement = -deficit * eta.denominator if deficit > 0 else min(-deficit, gate) * eta.numerator
        need = max(0, need - movement)
        if need > capacity:
            return None
        suffix += movement
        terminal_cap = min(terminal_cap, capacity + suffix)
    return need, suffix, terminal_cap


def quoted_policies(plan):
    return {f"{label}@{n}": (Q(label), n) for n in plan["history_required_days"] for label in plan["opening_excess_retained"]}


def check_phase(rows, initial, dates, plants, policies, eligible, inputs, ledger):
    gate, capacity, unit, scale, eta, reserve, stride = plants
    recent, prior = list(initial), date.min
    inventory = dict.fromkeys(policies, 0)
    checked, slots = 0, 0
    for day, row in zip(dates, rows, strict=True):
        current = date.fromisoformat(day)
        adjacent = current == prior + timedelta(days=1)
        require(row["date"] == day and row["continuous_from_previous_day"] == adjacent and
                row["arms"].keys() == policies.keys(), "complete paired candidate day, gap and arm records")
        history = recent[-14:]
        for label, details in row["arms"].items():
            keep, count = policies[label]
            carried = inventory[label]
            beginning = carried if adjacent else 0
            extra = keep * max(0, beginning - reserve)
            goal = reserve + (extra.numerator + extra.denominator - 1) // extra.denominator
            require(Q(details["opening_Wh"]) * unit == beginning and Q(details["selector_terminal_Wh"]) * unit == goal and
                    Q(details["inventory_at_gap_Wh"]) * unit == (0 if adjacent else carried) and
                    details["training_dates"] == history and len(history) == 14 and history[-1] < day and
                    details["required_historical_support"] == count, "chronological allowed history and exact interpolated stock")
            level = details["committed_basis_points"]
            require(0 <= level <= scale and level % stride == 0, "registered commitment grid")
            yes = sum(eligible(h, level, beginning, goal) for h in history)
            next_yes = None if level == scale else sum(eligible(h, level + stride, beginning, goal) for h in history)
            require(details["supported_days"] == yes and details["next_supported_days"] == next_yes and
                    details["supported_commitment"] == (yes >= count) and (level == 0 or yes >= count) and
                    (next_yes is None or next_yes < count), "day-level selected and next support")
            ending = ledger.ledger(inputs[day], details, beginning, gate, capacity, scale, eta, unit)
            full = Q(details["energy_Wh"]["unmet"]) == 0
            require(eligible(day, level, beginning, reserve) == (full and ending >= reserve) == details["full_service_and_reserve"]
                    and Q(details["reserve_shortfall_Wh"]) * unit == max(0, reserve - ending), "independently validated reserve and coverage")
            inventory[label] = ending
            checked += 1
            slots += len(inputs[day])
        prior = current
        recent.append(day)
    return checked, slots


def check_power(rate, plan, original, inherited, inputs, seed, dev, dates, note, result, ledger):
    seconds = inherited["native_seconds"]
    scale = inherited["fraction_scale"]
    eta = Q(inherited["round_trip_efficiency"])
    watt = 1000 * scale * (inherited["target_seconds"] // seconds)
    unit = watt * eta.denominator * (3600 // seconds)
    capacity = int(Q(inherited["usable_stock_Wh"]) * unit)
    floor = int(Q(plan["reserve_fraction"]) * capacity)
    gate = int(rate) * watt
    plants = gate, capacity, unit, scale, eta, floor, original["commitment_stride_basis_points"]

    @cache
    def limits(day, level):
        return backward(inputs[day], level, scale, gate, capacity, eta)

    def eligible(day, level, opening, close):
        terms = limits(day, level)
        if terms is None:
            return False
        lower, suffix, upper = terms
        return close <= upper and opening >= max(lower, close - suffix)

    policies = quoted_policies(plan)
    d_checks, d_slots = check_phase(note["rows"], seed, dev, plants, policies, eligible, inputs, ledger)
    e_checks, e_slots = check_phase(result["rows"], seed + dev, dates, plants, policies, eligible, inputs, ledger)
    for label in policies:
        require(ledger.independent_summary(note["rows"], label) == note["summary"][label] and
                ledger.independent_summary(result["rows"], label) == result["summary"][label], "independent stage totals")
        for month in sorted({d[:7] for d in dates}):
            rows = [r for r in result["rows"] if r["date"].startswith(month)]
            require(ledger.independent_summary(rows, label) == result["months"][label][month], "independent month totals")
    baseline = f'{plan["reference"]["retained"]}@{plan["reference"]["history_required"]}'
    scores = note["summary"]
    sensible = [tag for tag in policies if scores[tag]["full_service_and_reserve"] >= scores[baseline]["full_service_and_reserve"]]
    ranks = sorted(sensible, key=lambda tag: (Q(scores[tag]["delivered_Wh"]), -Q(scores[tag]["unmet_Wh"]),
                                             policies[tag][1], policies[tag][0]), reverse=True)
    require(ranks[0] == note["selected"] == result["selected"] and result["reference"] == baseline, "June-only selection")
    winner = ranks[0]
    counts = {k: v["full_service_and_reserve"] - result["months"][baseline][k]["full_service_and_reserve"]
              for k, v in result["months"][winner].items()}
    gain = Q(result["summary"][winner]["delivered_Wh"]) - Q(result["summary"][baseline]["delivered_Wh"])
    require(counts == result["selected_minus_reference_passing_days_by_month"] and
            gain == Q(result["selected_minus_reference_delivered_Wh"]) and
            result["criterion_met"] == (gain > 0 and all(n >= 0 for n in counts.values())), "declared main decision")
    return d_checks, e_checks, d_slots + e_slots, limits.cache_info().currsize


def main():
    plan = load(HERE / "protocol.json")
    parent, old, original, _, inherited, _, _ = bind(plan)
    source = old.parent_module("audit.py", "resolution_independent_input")
    runner = sys.modules["run"]
    sys.modules["run"] = parent
    try:
        ledger = parent.module_from(PARENT, "audit.py", "reserve_independent_ledger")
    finally:
        sys.modules["run"] = runner
    card_file = HERE / "results/selection.json"
    selection, result = load(card_file), load(HERE / "results/study.json")
    require(result["freeze_sha256"] == selection["freeze_sha256"] == digest(HERE / "freeze.json")
            and result["selection_sha256"] == digest(card_file), "exact June card and freeze linkage")
    seed, dev, dates = selection["history_seed_dates"], selection["development_dates"], result["evaluation_dates"]
    bins = inherited["target_seconds"] // inherited["native_seconds"]
    inputs, excluded = {}, []
    for day, value in source.source_days(inherited, bins):
        if isinstance(value, dict):
            excluded.append(value)
        else:
            before, after = value
            inputs[day] = list(source.exchange(after, before, "ten_second", bins))
    require(excluded == result["excluded"] and list(inputs) == seed + dev + dates, "independent complete date dispositions")
    rows = [check_power(rate, plan, original, inherited, inputs, seed, dev, dates, selection["by_power_W"][rate], record, ledger)
            for rate, record in result["by_power_W"].items()]
    require(result["primary_criterion_met"] == result["by_power_W"][str(plan["primary_cap_W"])]["criterion_met"], "exact primary report")
    d, e, slots, bounds = map(sum, zip(*rows, strict=True))
    print(json.dumps({"status": "PASS", "development_policy_days": d, "evaluation_policy_days": e,
                      "dispatch_bins": slots, "distinct_backward_stock_envelopes": bounds}))


if __name__ == "__main__":
    main()
