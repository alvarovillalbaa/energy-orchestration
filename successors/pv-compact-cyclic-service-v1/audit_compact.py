"""Rebuild worst inventories and exhaust all circular boundary-block pairs."""

import argparse
from collections import Counter
from fractions import Fraction as Q
from pathlib import Path

from run_compact import ARMS, ARTIFACT, WORKSPACE, admit, aggregate, bind, cases, encoded, facts, need, recorded
from robust import Bounds


def independent_extremes(total, lo, hi, n):
    counts = Counter()
    for remaining in range(n - 1, -1, -1):
        p = min(hi, total - remaining * lo)
        need(lo <= p <= hi, "independent attainable endpoint allocation")
        counts[p] += 1
        total -= p
    need(total == 0, "independent allocation preserves power")
    return counts.items()


def exact_capacity(totals, negatives):
    net = sum(totals)
    if net < 0:
        return None
    n = len(totals)
    bound = max(0, *(-neg for neg in negatives),
                *(full - net - neg for full, neg in zip(totals, negatives, strict=True)))
    for i, initial in enumerate(negatives):
        partial = initial
        for step in range(1, n):
            j = (i + step) % n
            bound = max(bound, -partial - negatives[j])
            partial += totals[j]
    return bound


def actual_metrics(arm, level, cap, grid):
    net, negative, max_discharge = [], [], 0
    for demand, powers in arm:
        target = level * demand
        deficits = surplus = 0
        for power, n in powers:
            if power < target:
                deficits += n * (target - power)
                max_discharge = max(max_discharge, target - power)
            else:
                surplus += n * min(cap, power - target)
        negative.append(-deficits * grid.efficiency_den)
        net.append(surplus * grid.efficiency_num + negative[-1])
    return Bounds(sum(net), exact_capacity(net, negative), max_discharge)


def blockers(metrics, cap, stock):
    reasons = []
    if metrics.discharge > cap:
        reasons.append("discharge_power")
    if metrics.replenishment < 0:
        reasons.append("daily_replenishment")
    elif metrics.stock_required > stock:
        reasons.append("capacity")
    return reasons


def check_point(case, level, cap, stock, grid, counts, feasible):
    metrics = actual_metrics(case, level, cap, grid)
    valid = not blockers(metrics, cap, stock)
    need(valid == feasible, "independent feasible and blocked grid points")
    counts["dispatch_points_checked"] += 1
    if metrics.stock_required is not None:
        counts["distinct_circular_boundary_pairs_checked"] += len(case) * (len(case) - 1)
    return facts(metrics, cap, stock, grid, blockers)


def audit(plan, grid, inputs, excluded, saved):
    need(saved["admitted_dates"] == len(inputs) and saved["excluded_missing_quarter_indices"] == excluded,
         "identical admission and exclusion roster")
    need(set(saved["by_gate_W"]) == {str(w) for w in plan["directional_cap_W"]}, "complete power gates")
    stock = Q(plan["usable_stock_Wh"]) * grid.energy_units_per_Wh
    counts = Counter()
    assemblies = {date: cases(rows, grid, independent_extremes) for date, rows in inputs.items()}
    for key, output in saved["by_gate_W"].items():
        cap = int(key) * grid.power_units_per_W
        need([r["date"] for r in output["dates"]] == list(inputs), "unchanged service dates")
        for result in output["dates"]:
            date = result["date"]
            need(set(result["arms"]) == set(ARMS), "all three summary arms")
            source = inputs[date]
            coarse = [(previous, ((power * grid.fraction_steps, grid.bins),)) for previous, power, _ in source]
            summaries = (*assemblies[date], coarse)
            arms = [result["arms"][name] for name in ARMS]
            ceiling = result["constant_mean_ceiling_basis_points"]
            levels = [*(arm["basis_points"] for arm in arms), ceiling]
            need(levels == sorted(levels) and all(type(x) is int and 0 <= x <= grid.fraction_steps for x in levels),
                 "ordered basis-point certificate")
            for i, (case, level) in enumerate(zip(summaries, levels, strict=True)):
                lower = check_point(case, level, cap, stock, grid, counts, True)
                higher = None if level == grid.fraction_steps else check_point(case, level + 1, cap, stock, grid, counts, False)
                if i < len(ARMS):
                    need(encoded(lower) == encoded(arms[i]["floor"]) and encoded(higher) == encoded(arms[i]["next"]),
                         "independent replenishment, stock and power certificates")
        need(encoded(aggregate(output["dates"], grid.fraction_steps)) == encoded(output["summary"]),
             "summary reconciles with verified dates")
    return {"status": "PASS", "gate_date_combinations": len(inputs) * len(saved["by_gate_W"]), **counts}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--exchange", type=Path, default=WORKSPACE / ARTIFACT)
    parser.add_argument("--freeze-sha256", required=True)
    parser.add_argument("--study-sha256", required=True)
    args = parser.parse_args()
    *inputs, freeze = bind(args.exchange)
    saved = recorded(admit(freeze, args.freeze_sha256), args.study_sha256)
    print(encoded(audit(*inputs, saved) | {"study_sha256": args.study_sha256}).decode(), end="")


if __name__ == "__main__":
    main()
