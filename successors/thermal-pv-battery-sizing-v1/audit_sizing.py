"""Check exact sizing inequalities by backward stock propagation."""

import argparse
from collections import Counter, defaultdict
from fractions import Fraction as Q
from itertools import product

from run_sizing import CAPS, admit, arguments, bind, encode, need, recorded
from audit_grid_cap import backward, check


def reverse_bounds(increments):
    running = need_for_zero = drawdown = terminal_headroom = Q(0)
    for i in range(len(increments) - 1, -1, -1):
        running += increments[i]
        need_for_zero = max(0, need_for_zero - increments[i])
        if i:
            drawdown = max(drawdown, need_for_zero)
            terminal_headroom = max(terminal_headroom, -running)
    return running, need_for_zero, max(drawdown, need_for_zero), max(terminal_headroom, -running)


def audit_requirement(tape, cap, plant, saved):
    excess = max(tape) - cap
    if excess > plant.discharge:
        need(saved["status"] == "discharge_power" and Q(saved["required_kW"]) == excess
             and tape[saved["slot"]] == max(tape), "exact converter-power obstruction")
        return None
    increments = [plant.hours * min((cap - n) / plant.eta_discharge, (cap - n) * plant.eta_charge,
                                    plant.charge * plant.eta_charge) for n in tape]
    total, opening, drawdown, headroom = reverse_bounds(increments)
    need(Q(saved["unbounded_increment_kWh"]) == total, "unbounded terminal energy increment")
    if total < 0:
        need(saved["status"] == "terminal_energy", "stock debt even with unlimited storage")
        return None
    need(saved["status"] == "feasible", "finite sizing when power and total energy are adequate")
    expected = {"opening_floor_kWh": opening, "drawdown_kWh": drawdown, "terminal_headroom_kWh": headroom}
    need(all(Q(saved[k]) == v for k, v in expected.items()), "complete backward sizing region")
    end = saved["opening_prefix_end"]
    a, b = saved["drawdown_interval"]
    suffix = saved["terminal_suffix_start"]
    n = len(tape)
    need(0 <= end <= n and 0 <= a <= b <= n and 0 <= suffix <= n, "valid active segment coordinates")
    need(-sum(increments[:end]) == opening and -sum(increments[a:b]) == drawdown
         and -sum(increments[suffix:]) == headroom, "tight prefix, drawdown and terminal witnesses")
    return opening, drawdown, headroom


def design_at(bounds, opening_floor):
    opening = max(opening_floor, *(entry[0] for entry in bounds))
    return {"opening_kWh": opening,
            "capacity_kWh": max(max(entry[1], opening + entry[2]) for entry in bounds)}


def verify_design(tape, cap, plant, design):
    chosen = plant._replace(opening=design["opening_kWh"], capacity=design["capacity_kWh"], closing=design["opening_kWh"])
    need(backward(tape, cap, chosen), "full feasible path and restoration of opening stock")


def compare_status(design, fallback, plant):
    if design is None:
        return fallback
    if design["opening_kWh"] <= plant.opening:
        return "capacity_only" if design["capacity_kWh"] > plant.capacity else "original"
    return "opening_and_capacity" if design["capacity_kWh"] > plant.capacity else "opening_only"


def audit(plant, solar, series, original, saved, marker):
    _, _, pairs = solar
    scenarios = sorted({tag for tag, _ in series})
    need(saved["study"] == marker["study"] and saved["freeze_sha256"] == marker["freeze_sha256"]
         and saved["window_count"] == len(pairs) == 75, "unchanged study and source calendar")
    fixed = {tag: max(Q(r["arms"]["baseline"]["with_battery_kW"]) for r in original["rows"] if r["forcing"] == tag)
             for tag in scenarios}
    lists = defaultdict(list)
    counts = {tag: {mode: Counter() for mode in CAPS} for tag in scenarios}
    stats = Counter()
    for ((dates, pv), tag), prior, row in zip(product(pairs.items(), scenarios), original["rows"], saved["rows"], strict=True):
        need(dates == tuple(row["dates"]) == tuple(prior["dates"]) and tag == row["forcing"] == prior["forcing"],
             "every window and forcing")
        baseline = prior["arms"]["baseline"]
        old_tape = [d - s for d, s in zip(series[tag, "baseline"], pv, strict=True)]
        check(old_tape, plant, baseline)
        stats["baseline_cap_certificates"] += 1
        tape = [d - s for d, s in zip(series[tag, "treatment"], pv, strict=True)]
        for mode, cap in zip(CAPS, (Q(baseline["with_battery_kW"]), fixed[tag]), strict=True):
            card = row["cases"][mode]
            need(Q(card["cap_kW"]) == cap, "same exact baseline-only cap")
            checked = audit_requirement(tape, cap, plant, card["requirements"])
            minimum = None if checked is None else design_at([checked], plant.opening)
            need(encode(card["minimum_design"]) == encode(minimum), "individual exact opening and capacity")
            label = compare_status(minimum, card["requirements"]["status"], plant)
            need(label == card["changes_required"], "exact intervention type")
            counts[tag][mode][label] += 1
            if minimum is not None:
                verify_design(tape, cap, plant, minimum)
                stats["feasible_paths_checked"] += 1
            if mode == "fixed_scenario":
                lists[tag].append((checked, tape))
            stats["treatment_regions_checked"] += 1
            stats["treatment_quarters_checked"] += len(tape)
    report = {}
    for tag, group in lists.items():
        needs = [bounds for bounds, _ in group]
        minimum = None if None in needs else design_at(needs, plant.opening)
        if minimum is not None:
            for _, tape in group:
                verify_design(tape, fixed[tag], plant, minimum)
                stats["common_design_paths_checked"] += 1
        report[tag] = {"fixed_cap_kW": fixed[tag], "common_design": minimum, "changes_required": counts[tag]}
    need(encode(report) == encode(saved["summary"]), "independent common opening and sizing summaries")
    return {"status": "PASS", **stats}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    arguments(cli)
    cli.add_argument("--freeze-sha256", required=True)
    cli.add_argument("--study-sha256", required=True)
    args = cli.parse_args()
    *inputs, freeze = bind(args.thermal_root, args.solar_root)
    marker = admit(freeze, args.freeze_sha256)
    result = recorded(marker, args.study_sha256)
    print(encode(audit(*inputs, result, marker) | {"study_sha256": args.study_sha256}).decode(), end="")


if __name__ == "__main__":
    main()
