"""Independent block settlement and exact boundary checks."""

import argparse
from fractions import Fraction as Q
from functools import cache
from math import lcm

from run_retention import admit, bind, encode, need, recorded

ZERO = (0, 0)


def add(a, b):
    return a[0] + b[0], a[1] + b[1]


def sub(a, b):
    return a[0] - b[0], a[1] - b[1]


def times(a, r):
    return a[0] * r, a[1] * r


def day_maps(tape, groups, efficiency, standby, unit, capacity, below=False):
    scale = lcm(efficiency.denominator, standby.denominator)
    e, s = int(efficiency * scale), int(standby * scale) * unit
    cap = (capacity * scale, 0)
    results = []
    for lo, hi in groups:
        forward = cap
        net = ZERO
        prefix = ZERO
        for block in tape[lo:hi]:
            gain = dip = ZERO
            for a, d, n in block:
                u = (n * (a * e - d * scale - s), -a * n if below else 0)
                gain = add(gain, u)
                dip = add(dip, min(ZERO, u))
            demand = times(dip, -1)
            if forward < demand:
                return scale, None
            prefix = max(prefix, sub(demand, net))
            net = add(net, gain)
            forward = min(add(forward, gain), add(cap, dip))
        results.append((prefix, net, forward))
    return scale, results


def openings(maps, runs, capacity, retention, repeated):
    scale, days = maps
    if days is None:
        return None
    if repeated:
        minimum = max(row[0] for row in days)
        limit = min(min(add(minimum, net), close) for _, net, close in days)
        if times(limit, retention) < minimum:
            return None
        return [minimum]
    result = []
    for lo, hi in runs:
        reserve = ZERO
        for prefix, net, close in reversed(days[lo:hi]):
            want = times(reserve, 1 / retention)
            if close < want:
                return None
            reserve = max(prefix, sub(want, net))
        if reserve > (capacity * scale, 0):
            return None
        result.append(reserve)
    return result


def audit(plan, old, scope, source, obligations, notes, reader, ancestor, result, pin):
    _, _, _, grid, ceiling, old_stock, archive, _ = source
    dates = [d for run in notes["runs"] for d in run]
    need(dates == list(archive) == result["admitted_dates"] and result["runs"] == notes["runs"]
         and result["excluded"] == notes["excluded"] and result["freeze_sha256"] == pin
         and result["study"] == plan["study"], "same measured cohorts")
    blocks_per_day = 86400 // grid.seconds // grid.bins
    groups = [(i * blocks_per_day, (i + 1) * blocks_per_day) for i in range(len(dates))]
    runs = [(dates.index(run[0]), dates.index(run[-1]) + 1) for run in notes["runs"]]
    unit, capacity = grid.power_units_per_W, old_stock // grid.efficiency_den
    wh = unit * (3600 // grid.seconds)
    need(Q(capacity, wh) == Q(old["deliverable_capacity_Wh"]), "same deliverable stock units")
    e0, e1 = map(Q, plan["efficiency_interval"])
    r0, r1 = map(Q, plan["retention_interval"])
    counts = {"exact_efficiency_arms": 0, "retention_arms": 0, "old_efficiency_controls": 0,
              "observed_opening_values_checked": 0, "arbitrary_opening_values_checked": 0}
    need(set(result["frontiers"]) == set(scope["gates_W"]), "all source power gates")
    for gate, summaries in result["frontiers"].items():
        need(set(summaries) == set(scope["summaries"]), "all source summary cases")
        gate_units = int(gate) * unit
        for arm, saved in summaries.items():
            levels = {x["date"]: x["basis_points"] for x in obligations["by_gate"][gate][arm]["rows"]}
            tape = []
            for date in dates:
                for lead, values, _ in reader.raw_blocks(archive[date], arm, ceiling, grid):
                    target = lead * levels[date]
                    need(sum(n for _, n in values) == grid.bins, "independent block lengths")
                    tape.append([(min(gate_units, max(0, p - target)), max(0, target - p), n) for p, n in values])
            excluded = [date for date, (lo, hi) in zip(dates, groups, strict=True)
                        if any(d > gate_units for block in tape[lo:hi] for _, d, _ in block)]
            need(saved["power_excluded"] == excluded and set(saved["by_standby_W"]) == set(plan["standby_W"]),
                 "same independent power limits and standby cases")
            for standby, arms in saved["by_standby_W"].items():
                aux = Q(standby)

                @cache
                def settle(e, strict=False):
                    return (1, None) if excluded else day_maps(tape, groups, e, aux, unit, capacity, strict)

                need(set(arms) == {"chronological", "any_order"}, "both order classes")
                for order, card in arms.items():
                    repeated = order == "any_order"

                    def chosen(e, retention, below=False):
                        return openings(settle(e, below), runs, capacity, retention, repeated)

                    need(set(card["by_retention"]) == set(plan["retention_slices"]) and
                         set(card["by_efficiency"]) == set(plan["efficiency_slices"]), "all registered parameters")
                    for rho, row in card["by_retention"].items():
                        r = Q(rho)
                        minimum = row["minimum"]
                        if minimum is None:
                            need(chosen(e1, r) is None and row["opening_Wh"] is None, "unreachable even at unit conversion")
                        else:
                            e = Q(minimum)
                            reserves = chosen(e, r)
                            need(e0 <= e <= e1 and reserves is not None, "minimum conversion feasible")
                            need(e == e0 or chosen(e, r, below=True) is None,
                                 "strictly lower efficiency excluded independently")
                            scale = settle(e)[0]
                            values = [Q(s[0], scale * wh) for s in reserves]
                            need(values == list(map(Q, row["opening_Wh"])), "exact minimum supplied opening")
                            counts["arbitrary_opening_values_checked" if repeated else
                                   "observed_opening_values_checked"] += len(values)
                        if r == 1:
                            need(minimum == ancestor["frontiers"][gate][arm][order]["min_efficiency"][str(aux)],
                                 "original no-loss efficiency slices")
                            counts["old_efficiency_controls"] += 1
                        counts["exact_efficiency_arms"] += 1
                    for label, bracket in card["by_efficiency"].items():
                        e = Q(label)
                        if bracket is None:
                            need(chosen(e, r1) is None, "no possible retention in the domain")
                        else:
                            lo, hi = map(Q, bracket)
                            need(r0 <= lo <= hi <= r1 and chosen(e, hi) is not None, "verified feasible retention endpoint")
                            if repeated and lo > r0:
                                _, maps = settle(e)
                                lower = max(day[0] for day in maps)
                                worst = min(min(add(lower, gain), cap) for _, gain, cap in maps)
                                need(lo == hi and lower > ZERO and times(worst, lo) == lower,
                                     "binding exact invariant retention limit")
                            elif lo == hi:
                                need(lo == r0, "domain supplies degenerate lower bracket")
                            else:
                                need(hi - lo == (r1 - r0) / 2 ** plan["retention_bisections"] and
                                     chosen(e, lo) is None, "exact chronological retention bracket")
                        counts["retention_arms"] += 1
    return {"status": "PASS", **counts}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freeze-sha256", required=True)
    parser.add_argument("--study-sha256", required=True)
    args = parser.parse_args()
    plan, old, scope, source, obligations, notes, reader, ancestor, metadata = bind(independent=True)
    marker = admit(plan, metadata, args.freeze_sha256)
    study = recorded(marker, args.study_sha256)
    checked = audit(plan, old, scope, source, obligations, notes, reader, ancestor, study, args.freeze_sha256)
    print(encode(checked | {"study_sha256": args.study_sha256}).decode(), end="")
