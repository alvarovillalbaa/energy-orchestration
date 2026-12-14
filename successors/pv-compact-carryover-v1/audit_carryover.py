"""Check exact thresholds using explicit quarter pairs and forward stock bounds."""

import argparse
from collections import Counter
from datetime import date, timedelta
from fractions import Fraction as Q
from functools import cache
from itertools import accumulate
from pathlib import Path
import sys

from run_carryover import ARMS, ARTIFACT, CLOCKS, PARENT, WORKSPACE, admit, bind, compact, encoded, need, recorded

sys.path.insert(0, str(PARENT))
from audit_compact import independent_extremes
sys.path.pop(0)


def explicit_days(blocks, level, cap, grid):
    totals, deficits = [], []
    power = 0
    for earlier, samples in blocks:
        target = earlier * level
        differences = [(generation - target, n) for generation, n in samples]
        power = max(power, -min(delta for delta, _ in differences))
        shortage = sum(-delta * n for delta, n in differences if delta < 0) * grid.efficiency_den
        accepted = sum(min(cap, delta) * n for delta, n in differences if delta > 0) * grid.efficiency_num
        deficits.append(shortage)
        totals.append(accepted - shortage)

    sums = list(accumulate(totals, initial=0))
    gain = sums[-1]
    prefix = max(loss - sums[i] for i, loss in enumerate(deficits))
    suffix = max(loss - gain + sums[i + 1] for i, loss in enumerate(deficits))
    # Each pair starts with a worst suffix and ends with a worst prefix.
    drawdown = max(deficits)
    for i, loss in enumerate(deficits):
        for j in range(i + 1, len(deficits)):
            drawdown = max(drawdown, loss + sums[i + 1] - sums[j] + deficits[j])
    return prefix, suffix, gain, drawdown, power


def affine_run(run, daily, stock, retention):
    slope, bias, ceiling = Q(1), Q(0), stock
    opening = Q(0)
    for label in run:
        prefix, suffix, gain, _, _ = daily[label]
        reachable = min(slope * stock + bias, ceiling)
        if reachable < prefix:
            return None, {"date": label, "required": prefix, "available": reachable}
        if slope:
            opening = max(opening, (prefix - bias) / slope)
        slope *= retention
        bias = retention * (bias + gain)
        ceiling = retention * min(ceiling + gain, stock - suffix)
    return opening, None


def independent_condition(daily, runs, cap, stock, retention, clock):
    for label, (_, _, _, _, power) in daily.items():
        if power > cap:
            return None, {"gate": "discharge_power", "date": label, "required": power, "available": cap}
    for label, (_, _, _, drawdown, _) in daily.items():
        if drawdown > stock:
            return None, {"gate": "within_day_capacity", "date": label, "required": drawdown, "available": stock}
    if clock == "observed_runs":
        openings = []
        for dates in runs:
            value, failed = affine_run(dates, daily, stock, retention)
            if failed:
                return None, {"gate": "observed_carryover", **failed}
            openings.append(value)
        return openings, None

    receiving = max(daily, key=lambda key: daily[key][0])
    required = daily[receiving][0]
    trials = (
        ("arbitrary_capacity_handoff", lambda day: retention * (stock - day[1])),
        ("arbitrary_replenishment", lambda day: retention * (required + day[2])),
    )
    for gate, project in trials:
        for label, day in daily.items():
            if project(day) < required:
                return None, {"gate": gate, "source_date": label, "receiving_date": receiving,
                              "required": required, "available": project(day)}
    return [Q(required)], None


def audit(plan, spec, grid, admitted, excluded, previous, result, pin):
    need(result["version"] == plan["version"] and result["freeze_sha256"] == pin
         and result["exchange_sha256"] == previous["exchange_sha256"], "registered result and source")
    current = date.fromisoformat(spec["first_date"])
    end = date.fromisoformat(spec["end_exclusive"])
    runs = [[]]
    while current < end:
        label = str(current)
        if label in admitted:
            runs[-1].append(label)
        elif runs[-1]:
            runs.append([])
        current += timedelta(days=1)
    runs = [dates for dates in runs if dates]
    need(result["observed_runs"] == runs and result["excluded_missing_quarter_indices"] == excluded,
         "independent run continuity and omissions")
    need(set(result["by_gate_W"]) == {str(w) for w in spec["directional_cap_W"]}, "both power gates")
    cases = {label: compact.cases(tape, grid, independent_extremes) for label, tape in admitted.items()}
    stock = Q(spec["usable_stock_Wh"]) * grid.energy_units_per_Wh
    percentages = [str(p) for p in plan["handoff_retention_percent"]]
    counts = Counter()
    witnesses = {}
    for power, cards in result["by_gate_W"].items():
        cap = int(power) * grid.power_units_per_W
        need(set(cards) == set(ARMS), "all summary arms")
        witnesses[power] = {}
        previous_arm = {}
        for i, arm in enumerate(ARMS):
            card = cards[arm]
            retained = previous["by_gate_W"][power]["dates"]
            least = min(row["arms"][arm]["basis_points"] for row in retained)
            need(card["least_daily_cyclic_basis_points"] == least, "inherited daily comparison")
            need(set(card["retention"]) == set(percentages), "all registered retentions")

            @cache
            def measurements(level):
                counts["independent_daily_metrics"] += len(cases)
                counts["boundary_quarter_pairs"] += sum(len(tape[i]) * (len(tape[i]) - 1) // 2 for tape in cases.values())
                return {label: explicit_days(tape[i], level, cap, grid) for label, tape in cases.items()}

            witnesses[power][arm] = {}
            lower = dict.fromkeys(CLOCKS, 0)
            for percentage in percentages:
                retention = Q(int(percentage), 100)
                observed = card["retention"][percentage]
                need(set(observed) == set(CLOCKS), "both chronology arms")
                witnesses[power][arm][percentage] = {}
                for clock in CLOCKS:
                    selected = observed[clock]
                    level = selected["basis_points"]
                    need(type(level) is int and lower[clock] <= level <= grid.fraction_steps
                         and previous_arm.get((percentage, clock), 0) <= level, "ordered bounded thresholds")
                    lower[clock] = level
                    previous_arm[percentage, clock] = level
                    opening, failure = independent_condition(measurements(level), runs, cap, stock, retention, clock)
                    need(failure is None and [x / grid.energy_units_per_Wh for x in opening]
                         == [Q(x) for x in selected["minimum_opening_Wh"]], "exact minimum opening stock")
                    counts["feasible_thresholds_checked"] += 1
                    if level < grid.fraction_steps:
                        _, next_failure = independent_condition(measurements(level + 1), runs, cap, stock, retention, clock)
                        need(next_failure is not None and next_failure["gate"] == selected["next_blocker"],
                             "independent adjacent grid exclusion")
                        denominator = grid.power_units_per_W if next_failure["gate"] == "discharge_power" else grid.energy_units_per_Wh
                        units = "W" if next_failure["gate"] == "discharge_power" else "Wh"
                        for key in ("available", "required"):
                            next_failure[key] = Q(next_failure[key], denominator)
                        witnesses[power][arm][percentage][clock] = next_failure | {"units": units}
                        counts["adjacent_exclusions_checked"] += 1
                    else:
                        need(selected["next_blocker"] is None, "full service at grid endpoint")
                need(lower["arbitrary_repetition"] <= min(least, lower["observed_runs"]),
                     "arbitrary repetition cannot exceed cyclic and observed bounds")
    return {"status": "PASS", "admitted_days": len(admitted), "observed_runs": len(runs),
            "next_grid_witnesses": witnesses, **counts}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exchange", type=Path, default=WORKSPACE / ARTIFACT)
    parser.add_argument("--freeze-sha256", required=True)
    parser.add_argument("--study-sha256", required=True)
    args = parser.parse_args()
    *inputs, freeze = bind(args.exchange)
    result = recorded(admit(freeze, args.freeze_sha256), args.study_sha256)
    print(encoded(audit(*inputs, result, args.freeze_sha256) | {"study_sha256": args.study_sha256}).decode(), end="")


if __name__ == "__main__":
    main()
