"""Audit maximum decisions, integer exclusion ranges and causal charge ledgers."""

import argparse
from collections import defaultdict
from fractions import Fraction as Q
import json
import sys

from study import FIRST, HERE, digest, encode, frozen, inputs, need, read

sys.path.insert(0, str(FIRST))
from audit_causal import card_minmax, explicit_tape, ledger, observed_band
sys.path.pop(0)


def residual_terms(cards, state, count, cap, grid):
    """Expand the independent hinge accounting into signed integer terms."""
    index, n, budget = state
    total, low, high, _ = cards[index]
    seen = count - n
    need(1 <= n <= count and max(n * low, total - seen * high) <= budget <=
         min(n * high, total - seen * low), "one realizable observed history")
    baseline, trend, terms = 0, 0, []
    for block_number, (full_budget, lo, hi, rate) in enumerate(cards[index:]):
        if block_number:
            n, budget = count, full_budget
        needed = n * rate
        baseline += budget * grid.efficiency_den
        trend -= needed * grid.efficiency_den
        terms.append((grid.efficiency_den, -budget, needed))
        if hi == lo:
            masses = [(lo, n)]
        else:
            upper_count, spare = divmod(budget - n * lo, hi - lo)
            masses = [(lo, n - upper_count - bool(spare)), (hi, upper_count)]
            if spare:
                masses.append((lo + spare, 1))
        for power, number in masses:
            if number:
                terms.append((number * (grid.efficiency_num - grid.efficiency_den), power, -rate))
                terms.append((-number * grid.efficiency_num, power - cap, -rate))
    return baseline, trend, terms


def integer_range_max(baseline, trend, terms, first, last):
    """Maximize over integers by propagating changes in consecutive differences."""
    value = baseline + trend * first
    difference = trend
    changes = defaultdict(int)
    for weight, offset, step in terms:
        initial = max(0, offset + step * first)
        value += weight * initial
        difference += weight * (max(0, offset + step * (first + 1)) - initial)
        if not step or not weight:
            continue
        pivot = -offset // step
        for k in (pivot, pivot + 1):
            if first < k < last:
                center = offset + step * k
                curvature = max(0, center - step) - 2 * max(0, center) + max(0, center + step)
                if curvature:
                    changes[k] += weight * curvature
    maximum, cursor = value, first
    for k, curvature in sorted(changes.items()):
        value += (k - cursor) * difference
        maximum = max(maximum, value)
        difference += curvature
        cursor = k
    end = value + (last - cursor) * difference
    return max(maximum, end), end


def bands(cards, level, cap, capacity, grid):
    tape = [(total, lo, hi, rate * level) for total, lo, hi, rate in cards]
    old, tail = observed_band(tape, cap, capacity, grid)
    minimum, edge = card_minmax(tape, tail, cap, grid)
    return old, (max(old[0], edge[0]), old[1]), minimum[0], tape, tail


def validate_row(row, cards, powers, parent, cap, capacity, grid, totals):
    maximum, upper = row["max_basis_points"], row["noncausal_basis_points"]
    need(0 <= maximum <= upper == parent["basis_points"], "bound to the archived noncausal optimum")
    inherited, causal, slack, tape, tail = bands(cards, maximum, cap, capacity, grid)
    need(slack >= 0 and 0 <= causal[0] <= causal[1] <= capacity and
         list(inherited) == row["inherited_opening_band_units"] and list(causal) == row["causal_opening_band_units"] and
         [Q(edge, grid.energy_units_per_Wh) for edge in causal] == list(map(Q, row["opening_band_Wh"])),
         "feasible maximum and exact reported opening band")
    totals["full_history_level_checks"] += 1
    unit = grid.fraction_steps * grid.bins
    traces = {"measured": (p * unit for p in powers), "early_low": explicit_tape(tape, grid.bins, False),
              "early_high": explicit_tape(tape, grid.bins, True)}
    need(row["witnesses"].keys() == traces.keys(), "same witness set")
    for name, values in traces.items():
        result = ledger(tape, values, tail, causal[0], capacity, cap, grid)
        need(json.loads(encode(result)) == row["witnesses"][name], "independent exact-policy ledger")
        totals["independent_witness_ledgers"] += 1

    cursor = upper
    for rejected in row["rejections"]:
        first, last = rejected["first"], rejected["last"]
        need(maximum < first <= last == cursor, "contiguous descending coverage")
        if "continuation" in rejected:
            state = rejected["continuation"]
            need(0 <= state[0] < len(cards), "valid witness block index")
            baseline, trend, terms = residual_terms(cards, state, grid.bins, cap, grid)
            largest, at_last = integer_range_max(baseline, trend, terms, first, last)
            need(largest < 0 and at_last == rejected["slack_at_last_units"], "every integer has negative fixed-history slack")
            totals["continuation_intervals"] += 1
        else:
            need(first == last, "singleton empty-band certificate")
            _, band, _, _, _ = bands(cards, last, cap, capacity, grid)
            need(band[0] > band[1] and list(band) == rejected["empty_band_units"], "independent empty band")
            totals["full_history_level_checks"] += 1
            totals["band_singletons"] += 1
        cursor = first - 1
        totals["covered_infeasible_levels"] += last - first + 1
    need(cursor == maximum, "every larger lattice level below the upper bound is excluded")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freeze-sha256", required=True)
    args = parser.parse_args()
    plan = read(HERE / "protocol.json")
    frozen(plan, args.freeze_sha256)
    _, _, _, grid, ceiling, capacity, known, upper = inputs(plan)
    path = HERE / "results/study.json"
    result = read(path)
    need(result["version"] == plan["version"] and result["freeze_sha256"] == args.freeze_sha256 and
         result["excluded"] == upper["excluded"] and result["by_gate"].keys() == upper["by_power_W"].keys(),
         "same study, cohort exclusions and power gates")
    need(read(HERE / "results/first-attempt.json") == {"exclusive": True, "freeze_sha256": args.freeze_sha256},
         "matching first-attempt marker")
    totals = dict.fromkeys(("day_gate_arm_maxima", "full_history_level_checks", "independent_witness_ledgers",
                            "continuation_intervals", "band_singletons", "covered_infeasible_levels"), 0)
    unit = grid.fraction_steps * grid.bins
    for gate, arms in result["by_gate"].items():
        cap = int(gate) * grid.power_units_per_W
        need(arms.keys() == set(plan["summary_arms"]), "both summary arms")
        for arm, report in arms.items():
            rows = report["rows"]
            parents = upper["by_power_W"][gate][arm]["rows"]
            need([r["date"] for r in rows] == [p["date"] for p in parents] == list(known), "same ordered dates")
            for row, parent in zip(rows, parents, strict=True):
                values, history = known[row["date"]]
                target = sum(history)
                cards = []
                for start in range(0, len(values), grid.bins):
                    block = values[start:start + grid.bins]
                    lo, hi = (min(block), max(block)) if arm == "mean_and_extrema" else (0, ceiling)
                    budget = sum(block)
                    cards.append((budget * unit, lo * unit, hi * unit, target))
                    target = budget
                validate_row(row, cards, values, parent["common_per_day"], cap, capacity, grid, totals)
                totals["day_gate_arm_maxima"] += 1
            levels = [r["max_basis_points"] for r in rows]
            bounds = [p["common_per_day"]["basis_points"] for p in parents]
            loss = [b - m for b, m in zip(bounds, levels, strict=True)]
            expected = {"positive_maximum_days": sum(1 for m in levels if m), "retained_parent_days": loss.count(0),
                        "minimum_maximum_basis_points": min(levels), "largest_maximum_basis_points": max(levels),
                        "mean_maximum_basis_points": str(Q(sum(levels), len(levels))),
                        "mean_parent_basis_points": str(Q(sum(bounds), len(bounds))), "worst_loss_basis_points": max(loss),
                        "rejection_intervals": sum(len(r["rejections"]) for r in rows), "covered_infeasible_levels": sum(loss)}
            need(report["summary"] == expected, "independent aggregate of audited rows")
    need(totals["day_gate_arm_maxima"] == 224, "complete cohort, power and summary coverage")
    print(json.dumps({"status": "PASS", "study_sha256": digest(path), **totals}, sort_keys=True))


if __name__ == "__main__":
    main()
