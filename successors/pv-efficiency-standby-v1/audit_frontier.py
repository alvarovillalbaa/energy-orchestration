"""Rebuild linear separators and check exact vertices by block settlement."""

import argparse
from fractions import Fraction as Q
from itertools import combinations
from math import lcm

from run_frontier import HERE, bind, check_freeze, digest, encode, need, read


def region(data, rectangle):
    eta, standby = rectangle
    edges = [(1, 0, -eta[0]), (-1, 0, eta[1]), (0, 1, -standby[0]), (0, -1, standby[1]), *data]
    points = set()
    for (a, b, c), (d, e, f) in combinations(edges, 2):
        det = a*e - b*d
        if not det:
            continue
        x, y = Q(b*f-c*e, det), Q(c*d-a*f, det)
        if all(u*x+v*y+w >= 0 for u, v, w in edges):
            points.add((x, y))
    return hull(points)


def hull(points):
    order = sorted(set(points))
    if len(order) < 3:
        return set(order)

    def side(sequence):
        result = []
        for c in sequence:
            while len(result) >= 2:
                a, b = result[-2:]
                if (b[0]-a[0])*(c[1]-a[1]) - (b[1]-a[1])*(c[0]-a[0]) > 0:
                    break
                result.pop()
            result.append(c)
        return result

    return set(side(order) + side(reversed(order)))


def verify_witness(tape, cut, runs, days, capacity, unit, repeated):
    windows = cut["windows"]
    formula = cut["line"]
    x, s = map(Q, cut["failed_point"])
    kind = cut["kind"]
    for start, end, edge_a, edge_b in windows:
        need(0 <= start <= end <= len(tape) and type(edge_a) is type(edge_b) is bool, "valid witness block range")
    if kind == "repeated_day_gain":
        need(repeated and len(windows) == 1, "one repeated day")
        a, b, c, d = windows[0]
        need((a,b) in days and not (c or d), "complete repeated day net")
        budget = 0
    elif kind == "arbitrary_handoff":
        need(repeated and len(windows) == 2, "two adjacent profile copies")
        (a,b,_,suffix_closes), (c,d,prefix_opens,_) = windows
        need(not (suffix_closes or prefix_opens) and any(lo <= a <= b == hi for lo, hi in days)
             and any(lo == c <= d <= hi for lo, hi in days), "attaining suffix and prefix at midnight")
        budget = capacity
    else:
        allowed = days if repeated else runs
        need(kind == ("within_day" if repeated else "chronological_drawdown") and len(windows) == 1,
             "one drawdown of the specified chronology")
        a,b,_,_ = windows[0]
        need(any(lo <= a < b <= hi for lo, hi in allowed), "attainable contiguous drawdown")
        budget = capacity

    inp = out = length = 0
    scale = lcm(x.denominator, s.denominator)
    alpha, aux = int(x*scale), int(s*scale)*unit
    for a, b, partial_left, partial_right in windows:
        for i in range(a,b):
            trimmed = (i == a and partial_left) or (i == b-1 and partial_right)
            for add, take, repeat in tape[i]:
                if trimmed and add*alpha - take*scale >= aux:
                    continue
                inp += add*repeat
                out += take*repeat
                length += repeat
    need(formula == [inp, -unit*length, budget - out] and length > 0, "exact global witness coefficients")
    need(inp*x - unit*length*s + budget-out < 0, "cut excludes the failed point")


def settlement(tape, pt, unit, stock):
    e, s = pt
    scale = lcm(e.denominator, s.denominator)
    alpha, aux = int(e*scale), int(s*scale)*unit
    flows = []
    for block in tape:
        increments = [(alpha*c - scale*d - aux) * n for c,d,n in block]
        flows.append((sum(increments), sum(min(v,0) for v in increments)))
    return flows, stock*scale


def admit_vertex(tape, pt, unit, stock, runs, days, repeated):
    flows, cap = settlement(tape, pt, unit, stock)

    def forward(start, path):
        for gain, dip in path:
            if start < -dip:
                return None
            start = min(start + gain, cap + dip)
        return start

    if not repeated:
        return all(forward(cap, flows[a:b]) is not None for a,b in runs)
    opening = 0
    all_days = [flows[a:b] for a,b in days]
    for block in all_days:
        if sum(net for net,_ in block) < 0:
            return False
        reserve = 0
        for gain, dip in reversed(block):
            reserve = max(-dip, reserve-gain)
        opening = max(opening, reserve)
    if opening > cap:
        return False
    return all((close := forward(opening, block)) is not None and close >= opening for block in all_days)


def slice_region(vertices, key, values):
    output = {}
    for value in values:
        at = {v[1-key] for v in vertices if v[key] == value}
        for p,q in combinations(vertices,2):
            if min(p[key], q[key]) < value < max(p[key], q[key]):
                f = (value-p[key]) / (q[key]-p[key])
                at.add(p[1-key] + f*(q[1-key]-p[1-key]))
        selected = (max if key == 0 else min)(at, default=None)
        output[str(value)] = None if selected is None else str(selected)
    return output


def audit(plan, bound, result, pin):
    parent, source, daily, notes, inherited = bound
    _, _, _, grid, ceiling, old, archive, _ = source
    dates = [date for run in notes["runs"] for date in run]
    bins = 86400//grid.seconds//grid.bins
    runs = [(dates.index(run[0])*bins, (dates.index(run[-1])+1)*bins) for run in notes["runs"]]
    days = [(i*bins, (i+1)*bins) for i in range(len(dates))]
    unit, capacity = grid.power_units_per_W, old//grid.efficiency_den
    need(result["study"] == plan["study"] and result["freeze_sha256"] == pin and
         result["dates"] == dates and result["runs"] == notes["runs"] and result["excluded"] == notes["excluded"]
         and result["capacity_power_slot_units"] == capacity and result["power_units_per_W"] == unit
         and result["step_s"] == grid.seconds and result["slots_per_summary"] == grid.bins, "same scenario coordinates")
    limits = [list(map(Q, plan[k])) for k in ("conversion_efficiency_interval", "standby_interval_W")]
    stats = {"regions": 0, "vertices": 0, "attainable_cuts": 0, "audited_slices": 0}
    need(set(result["frontiers"]) == set(parent["gates_W"]), "complete converter denominator")
    for gate, arms in result["frontiers"].items():
        need(set(arms) == set(parent["summaries"]), "complete summary arms")
        cap = int(gate)*unit
        for arm, results in arms.items():
            targets = {row["date"]:row["basis_points"] for row in daily["by_gate"][gate][arm]["rows"]}
            tape = []
            for date in dates:
                for prev, parts, _ in inherited.raw_blocks(archive[date], arm, ceiling, grid):
                    level = prev*targets[date]
                    need(sum(count for _, count in parts) == grid.bins, "exact summary duration")
                    tape.append([(min(cap, max(power-level,0)), max(level-power,0), count) for power,count in parts])
            blocked = [date for date, (a,b) in zip(dates,days,strict=True)
                       if max(d for block in tape[a:b] for _,d,_ in block) > cap]
            need(blocked == results["power_infeasible_dates"], "independent converter limits")
            for mode, repeated in [("chronological", False), ("any_order", True)]:
                card = results[mode]
                for cut in card["cuts"]:
                    verify_witness(tape, cut, runs, days, capacity, unit, repeated)
                vertices = [tuple(map(Q,p)) for p in card["vertices"]]
                independent = set() if blocked else region([cut["line"] for cut in card["cuts"]], limits)
                need(hull(vertices) == independent and all(
                    admit_vertex(tape, point, unit, capacity, runs, days, repeated) for point in vertices),
                    "exact half-plane intersections and independent capacity feasibility")
                for key, metric, labels in [(0, "max_standby_W", "efficiency_slices"),
                                            (1, "min_efficiency", "standby_slices_W")]:
                    need(slice_region(vertices, key, map(Q, plan[labels])) == card[metric], "independent slice intercepts")
                    stats["audited_slices"] += len(plan[labels])
                stats["regions"] += 1
                stats["vertices"] += len(vertices)
                stats["attainable_cuts"] += len(card["cuts"])
    return {"status": "PASS", **stats}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freeze-sha256", required=True)
    args = parser.parse_args()
    plan = read(HERE / "protocol.json")
    check_freeze(plan, args.freeze_sha256)
    p = HERE / "results/study.json"
    report = audit(plan, bind(plan, independent=True), read(p), args.freeze_sha256)
    print(encode(report | {"study_sha256": digest(p)}).decode(), end="")
