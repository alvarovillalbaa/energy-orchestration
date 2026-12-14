"""Verify the terminal tolerance with independent stock inequalities and ledgers."""

import argparse
from fractions import Fraction as Q
from itertools import pairwise
import json
from math import ceil, floor
import sys

from run_tolerance import HERE, bind, digest, encode, frozen, need, parent, read

sys.path.insert(0, str(parent.FIRST))
from audit_causal import card_minmax, explicit_tape, local, observed_band
sys.path.pop(0)


def clipped_band(support, capacity, below, above):
    """Solve piecewise-affine constraints on terminal endpoints directly."""
    prefix, suffix_headroom, end_min, width = support
    boundaries = sorted({0, capacity, min(capacity, below), max(0, capacity - above)})
    feasible = []

    def margins(opening):
        lower, upper = max(0, opening - below), min(capacity, opening + above)
        return opening - prefix, suffix_headroom - lower, upper - end_min, upper - lower - width

    for a, b in pairwise(boundaries):
        left, right = a, b
        for p, q in zip(margins(a), margins(b), strict=True):
            if p < 0 and q < 0:
                break
            if p < 0:
                left = max(left, ceil(a + Q(-p * (b - a), q - p)))
            if q < 0:
                right = min(right, floor(a + Q(-p * (b - a), q - p)))
        else:
            if left <= right:
                feasible.append((left, right))
    if not feasible:
        return None
    need(all(a[1] + 1 >= b[0] for a, b in pairwise(feasible)), "interval of viable opening stocks")
    return feasible[0][0], feasible[-1][1]


def check_modes(card, support, capacity, grid, stats):
    a, h, e, g = support
    required_shortfall = max(0, a - h, a + g - capacity)
    needed_joint = max(g, e - h)
    need(card["support_units"] == list(support) and card["minimum_shortfall_units"] == required_shortfall and
         card["joint_allowance_floor_units"] == needed_joint, "exact feasible-budget inequalities")
    if required_shortfall:
        need(clipped_band(support, capacity, required_shortfall - 1, capacity) is None,
             "even full surplus cannot cure the missing shortfall allowance")
        stats["shortfall_floor_rejections"] += 1
    need(clipped_band(support, capacity, required_shortfall, capacity) is not None,
         "minimum shortfall supports some allowance")
    patterns = {"symmetric": (1, 1), "shortfall_only": (1, 0), "surplus_only": (0, 1)}
    need(card["modes"].keys() == patterns.keys(), "three tolerance shapes")
    u = grid.energy_units_per_Wh
    for name, (k, l) in patterns.items():
        mode = card["modes"][name]
        if mode is None:
            need(clipped_band(support, capacity, k * capacity, l * capacity) is None,
                 "the registered unilateral allowance is impossible")
            stats["unavailable_modes"] += 1
            continue
        below, above = mode["allowance_units"]
        size = max(below, above)
        need(0 <= size <= capacity and (below, above) == (k * size, l * size), "correct direction and tolerance lattice")
        band = clipped_band(support, capacity, below, above)
        need(band is not None and list(band) == mode["opening_band_units"] and
             [Q(x, u) for x in band] == list(map(Q, mode["opening_band_Wh"])) and
             [Q(below, u), Q(above, u)] == list(map(Q, mode["allowance_Wh"])), "independent clipped opening band")
        if size:
            need(clipped_band(support, capacity, k * (size - 1), l * (size - 1)) is None,
                 "previous lattice point is infeasible")
            stats["preceding_levels_rejected"] += 1
        stats["bounded_modes"] += 1


def measured_ledger(tape, sequence, tail, mode, capacity, cap, grid):
    start = mode["opening_band_units"][0]
    lower = max(0, start - mode["allowance_units"][0])
    upper = min(capacity, start + mode["allowance_units"][1])
    x = low = high = start
    draw = credit = loss = 0
    path = iter(sequence)
    for i, (total, lo, hi, target) in enumerate(tape):
        suffix_mass, suffix_prefix, suffix_draw = tail[i + 1]
        for left in range(grid.bins - 1, -1, -1):
            y = next(path)
            total -= y
            need(lo <= y <= hi and lo * left <= total <= hi * left, "independent tape fits revealed power and residual sum")
            net, prefix, depletion = local(left, total, lo, hi, target, cap, grid)
            l = max(prefix, suffix_prefix - net, lower - suffix_mass - net)
            u = min(capacity, upper + depletion + suffix_draw)
            demand = max(0, target - y)
            supply = max(0, y - target)
            need(demand <= cap, "independent converter discharge check")
            out = demand * grid.efficiency_den
            least = x - out
            most = least + min(supply, cap) * grid.efficiency_num
            following = max(least, l)
            need(l <= following <= u and following <= most, "independent viable action")
            addition = following - least
            draw += out
            credit += addition
            loss += supply * grid.efficiency_num - addition
            x = following
            low, high = min(low, x), max(high, x)
    need(next(path, None) is None and lower <= x <= upper and x + draw == start + credit, "exact final interval and ledger")
    units = grid.energy_units_per_Wh
    return {"opening_Wh": Q(start, units), "closing_Wh": Q(x, units), "least_stock_Wh": Q(low, units),
            "peak_stock_Wh": Q(high, units), "charged_Wh": Q(credit, units), "withdrawn_Wh": Q(draw, units),
            "curtailed_ac_Wh": Q(loss * grid.efficiency_den, units * grid.efficiency_num)}


def verify_ledgers(saved, modes, tape, tail, values, cap, capacity, grid, stats, stress):
    need(saved.keys() == {key for key, value in modes.items() if value is not None}, "all and only feasible policy modes")
    unit = grid.fraction_steps * grid.bins
    for name, records in saved.items():
        sequences = {"measured": (p * unit for p in values)}
        if stress and name == "symmetric":
            sequences["early_low"] = explicit_tape(tape, grid.bins, False)
            sequences["early_high"] = explicit_tape(tape, grid.bins, True)
        need(sequences.keys() == records.keys(), "all registered measured and stress tapes")
        for source, path in sequences.items():
            result = measured_ledger(tape, path, tail, modes[name], capacity, cap, grid)
            need(json.loads(encode(result)) == records[source], "independent exact tolerance ledger")
            stats["independent_ledgers"] += 1


def verify_summary(rows, saved, grid):
    r = [m["modes"]["symmetric"]["allowance_units"][0] for m in rows]
    s = [m["modes"]["shortfall_only"]["allowance_units"][0] for m in rows]
    t = [m["modes"]["surplus_only"]["allowance_units"][1] for m in rows if m["modes"]["surplus_only"] is not None]
    w = grid.energy_units_per_Wh
    expected = {"zero_symmetric_days": sum(x == 0 for x in r), "symmetric_mean_Wh": Q(sum(r), len(r) * w),
                "symmetric_worst_Wh": Q(max(r), w), "shortfall_only_worst_Wh": Q(max(s), w),
                "surplus_only_available_days": len(t), "surplus_only_available_worst_Wh": Q(max(t), w) if t else None}
    need(json.loads(encode(expected)) == saved, "independent daily tolerance summary")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freeze-sha256", required=True)
    args = parser.parse_args()
    plan = read(HERE / "protocol.json")
    frozen(plan, args.freeze_sha256)
    (_, _, _, grid, ceiling, capacity, known, inherited), previous = bind(plan)
    path = HERE / "results/study.json"
    result = read(path)
    need(read(HERE / "results/first-attempt.json") == {"exclusive": True, "freeze_sha256": args.freeze_sha256} and
         (result["version"], result["freeze_sha256"], result["excluded"]) == (plan["version"], args.freeze_sha256, inherited["excluded"]),
         "same version, first attempt and complete-day cohort")
    need(result["by_gate"].keys() == inherited["by_power_W"].keys(), "both converter caps")
    stats = dict.fromkeys(("case_rows", "bounded_modes", "unavailable_modes", "preceding_levels_rejected",
                           "shortfall_floor_rejections", "common_opening_groups", "independent_ledgers"), 0)
    unit = grid.fraction_steps * grid.bins
    for gate, arms in result["by_gate"].items():
        cap = int(gate) * grid.power_units_per_W
        need(arms.keys() == inherited["by_power_W"][gate].keys(), "both summary designs")
        for arm, group in arms.items():
            common = group["common_opening"]
            supports = []
            need(common["measured_by_date"].keys() == known.keys(), "same dates for common openings")
            prior = previous["by_gate"][gate][arm]["rows"]
            for row, top in zip(group["rows"], prior, strict=True):
                date, level = row["date"], row["basis_points"]
                need(date == top["date"] and level == top["noncausal_basis_points"], "same archived delivery benchmark")
                power, history = known[date]
                tape = []
                prior_demand = sum(history)
                for i in range(0, len(power), grid.bins):
                    segment = power[i:i + grid.bins]
                    lo, hi = (min(segment), max(segment)) if arm == "mean_and_extrema" else (0, ceiling)
                    total = sum(segment)
                    tape.append((total * unit, lo * unit, hi * unit, prior_demand * level))
                    prior_demand = total
                old, tail = observed_band(tape, cap, capacity, grid)
                weaker, narrower = card_minmax(tape, tail, cap, grid)
                support = (*old, narrower[0], max(0, -weaker[0]))
                supports.append(support)
                check_modes(row, support, capacity, grid, stats)
                need((row["modes"]["symmetric"]["allowance_units"][0] == 0) == (top["max_basis_points"] == level),
                     "same exact-restoration classifications")
                verify_ledgers(row["ledgers"], row["modes"], tape, tail, power, cap, capacity, grid, stats, True)
                for mode in common["modes"].values():
                    if mode is not None:
                        allowed = clipped_band(support, capacity, *mode["allowance_units"])
                        need(allowed and allowed[0] <= mode["opening_band_units"][0] <= mode["opening_band_units"][1] <= allowed[1],
                             "shared opening valid in each individual date")
                verify_ledgers(common["measured_by_date"][date], common["modes"], tape, tail, power, cap, capacity, grid, stats, False)
                stats["case_rows"] += 1
            columns = list(zip(*supports, strict=True))
            support = tuple(fn(values) for fn, values in zip((max, min, max, max), columns, strict=True))
            check_modes(common, support, capacity, grid, stats)
            verify_summary(group["rows"], group["summary"], grid)
            stats["common_opening_groups"] += 1
    need(stats["case_rows"] == 224 and stats["common_opening_groups"] == 4, "complete cohort and comparison gates")
    print(json.dumps({"status": "PASS", "study_sha256": digest(path), **stats}, sort_keys=True))


if __name__ == "__main__":
    main()
