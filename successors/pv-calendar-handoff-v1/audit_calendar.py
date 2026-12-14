"""Reconstruct daily settlement and verify every graph certificate."""

import argparse
from collections import Counter
from datetime import date
from fractions import Fraction as Q

from run_calendar import admit, bind, encode, need, recorded
from audit_retention import day_maps, openings


def certificate_rejection(proof, daily, allowed, retention):
    if proof["kind"] == "negative_self_repeat":
        index = proof["day"]
        need(retention == 1 and index in allowed[index] and daily[index][1] < 0,
             "negative net under indefinite self repeat")
        return "negative_self_repeat"
    need(proof["kind"] == "affine_predecessors", "known exclusion certificate")
    records = proof["trace"]
    vertices = [r["day"] for r in records]
    bound = {r["day"]: Q(r["opening_upper_Wh"]) for r in records}
    need(vertices and len(bound) == len(vertices) and vertices[0] == proof["target"], "ordered unique predecessor trace")
    for position, row in enumerate(records):
        this, previous = row["day"], row["parent"]
        need(0 <= this < len(daily) and previous in allowed[this], "permitted trace transition")
        if row["bound"] == "closing_cap":
            need(position == len(records) - 1 and bound[this] == retention * daily[previous][2],
                 "correct trace terminal closing cap")
        else:
            need(row["bound"] == "gain" and previous in bound
                 and (previous == vertices[position + 1] if position + 1 < len(vertices) else retention < 1)
                 and bound[this] == retention * (bound[previous] + daily[previous][1]),
                 "correct predecessor stock equation")
    need(bound[vertices[0]] < daily[vertices[0]][0], "trace refutes required opening")
    return records[-1]["bound"]


def necessity(proof, days, graph):
    r = Q(proof["ratio"])
    kind = proof["kind"]
    if kind == "direct_handoff":
        d, e = proof["source"], proof["target"]
        need(d in graph[e] and days[d][2] > 0 and days[e][0] == r * days[d][2],
             "certified necessary handoff ratio")
    elif kind == "self_replenishment":
        d = proof["day"]
        a, g, _ = days[d]
        need(d in graph[d] and a + g > 0 and a == r * (a + g), "certified self-replenishment ratio")
    else:
        need(kind == "domain_floor" and r == 0, "unconditional retention floor")
    return r


def verify_graph(card, daily, graph, capacity, rounds):
    if card["threshold"] is None:
        kind = certificate_rejection(card["unit_retention_exclusion"], daily, graph, Q(1))
        return None, 0, "unit_excluded/" + kind
    lo, hi = map(Q, card["threshold"])
    x = list(map(Q, card["opening_invariant_Wh"]))
    need(0 <= lo <= hi <= 1 and all(a <= stock <= capacity
                                     for (a, _, _), stock in zip(daily, x, strict=True)), "full feasible opening vector")
    close = [min(c, stock + g) for (_, g, c), stock in zip(daily, x, strict=True)]
    need(all(hi * close[i] >= x[j] for j, group in enumerate(graph) for i in group),
         "upper invariant fails an admitted edge")
    if lo == hi:
        need(necessity(card["exact_boundary"], daily, graph) == hi, "exact threshold by a necessary condition")
        kind = "exact/" + card["exact_boundary"]["kind"]
    else:
        floor = necessity(card["necessary_bound"], daily, graph)
        need(0 <= floor <= lo and hi - lo == (1 - floor) / 2**rounds, "complete fixed-width inverse search")
        kind = "bracket/" + certificate_rejection(card["excluded_lower_endpoint"], daily, graph, lo)
    return (lo, hi), sum(map(len, graph)), kind


def verify_chronological(card, daily, maps, runs, capacity, wh):
    def at(r):
        if r:
            return openings(maps, runs, capacity, r, False)
        _, base = maps
        if any(d[0] != (0, 0) for start, end in runs for d in base[start + 1:end]):
            return None
        return [base[start][0] for start, _ in runs]

    if card["threshold"] is None:
        need(at(Q(1)) is None, "chronological full-retention exclusion")
        return None
    lo, hi = map(Q, card["threshold"])
    values = at(hi)
    need(0 <= lo <= hi <= 1 and values is not None and
         list(map(Q, card["opening_Wh_by_run"])) == [Q(v[0], maps[0] * wh) for v in values],
         "independent chronological opening certificate")
    if lo == hi:
        if lo:
            day = card["exact_edge_source"]
            need(any(start <= day < end - 1 for start, end in runs)
                 and daily[day][2] > 0 and lo * daily[day][2] == daily[day + 1][0],
                 "actual chronological handoff attains the minimum")
    else:
        need(at(lo) is None, "excluded chronological lower endpoint")
    return lo, hi


def audit(plan, old, source, obligations, notes, reader, receipt, previous, result, pin):
    grid, ceiling, stock, archive = source[3:7]
    dates = list(archive)
    output_dates = result["dates"]
    need(dates == output_dates == [d for span in notes["runs"] for d in span] and len(dates) == 56
         and result["observed_runs"] == notes["runs"] and result["excluded_dates"] == notes["excluded"]
         and result["study"] == plan["study"] and result["freeze_sha256"] == pin, "matched source catalogue")
    actual = [date.fromisoformat(value) for value in dates]
    maximum = (actual[-1] - actual[0]).days
    need(maximum == result["maximum_radius_days"] and actual == sorted(set(actual)), "all distinct calendar dates")
    gate, arm, aux = (plan["converter_W"], plan["summary"], plan["standby_W"])
    maps_per_day = 86400 // grid.seconds // grid.bins
    groups = [(i * maps_per_day, (i + 1) * maps_per_day) for i in range(len(dates))]
    runs = [(dates.index(span[0]), dates.index(span[-1]) + 1) for span in notes["runs"]]
    unit, capacity = grid.power_units_per_W, stock // grid.efficiency_den
    wh = unit * (3600 // grid.seconds)
    capacity_wh = Q(capacity, wh)
    need(capacity_wh == Q(result["capacity_Wh"]) == Q(old["deliverable_capacity_Wh"]), "same stock units")
    limit = int(gate) * unit
    commitments = {r["date"]: r["basis_points"] for r in obligations["by_gate"][gate][arm]["rows"]}
    tape = []
    for d in dates:
        for previous_mean, slots, _ in reader.raw_blocks(archive[d], arm, ceiling, grid):
            target = previous_mean * commitments[d]
            entries = [(min(limit, max(0, power - target)), max(0, target - power), count)
                       for power, count in slots]
            need(sum(n for _, _, n in entries) == grid.bins and all(p <= limit for _, p, _ in entries),
                 "independent block and converter support")
            tape.append(entries)
    need(len(tape) == groups[-1][1], "complete delivery blocks")
    old_results = previous["minimum_retention"][gate][arm][aux]
    need(set(result["by_efficiency"]) == set(plan["efficiencies"]), "complete conversion roster")
    counts = Counter()
    for eta, card in result["by_efficiency"].items():
        maps = day_maps(tape, groups, Q(eta), Q(aux), unit, capacity)
        scale, raw = maps
        need(raw is not None, "full stock covers each independently reconstructed day")
        days = [tuple(Q(x[0], scale * wh) for x in row) for row in raw]
        need([tuple(map(Q, row)) for row in card["daily_maps_Wh"]] == days, "independently settled daily maps")
        observed = verify_chronological(card["chronological"], days, maps, runs, capacity, wh)
        counts["daily_maps"] += len(days)
        counts["chronological_references"] += 1
        by_radius = card["by_calendar_radius_days"]
        need(set(by_radius) == {str(i) for i in range(maximum + 1)}, "every integer date radius")
        earliest_exclusion = False
        previous_lower = Q(0)
        for radius in range(maximum + 1):
            graph = [set(i for i, d in enumerate(actual) if abs((d - a).days) <= radius) for a in actual]
            answer, edges, kind = verify_graph(by_radius[str(radius)], days, graph, capacity_wh,
                                               plan["retention_bisections"])
            counts[kind] += 1
            counts["graph_cases"] += 1
            counts["invariant_edge_checks"] += edges
            if radius:
                need(all(j in graph[j + 1] for start, end in runs for j in range(start, end - 1)),
                     "includes all observed handoffs once radius is at least one")
            if answer is None:
                earliest_exclusion = True
            else:
                lo, hi = answer
                need(not earliest_exclusion and previous_lower <= hi, "nested date supports")
                previous_lower = lo
                if radius and observed is not None:
                    need(observed[0] <= hi, "bounds respect contained observed runs")
            if radius == maximum:
                if eta in old_results["any_order"]:
                    old_card = old_results["any_order"][eta]
                    need(answer == (None if old_card is None else tuple(map(Q, old_card["bracket"]))),
                         "exact unrestricted control")
                independent = openings(maps, runs, capacity, Q(1), True) is not None
                need((answer is not None) == independent, "independent unrestricted feasibility")
        if eta == "0.90":
            expected = Q(receipt["primary"]["boundary_at_90_percent_conversion"]["exact_chronological_retention"])
            need(observed == (expected, expected), "exact observed-order control")
    return {"status": "PASS", "source_blocks_per_slice": len(tape), "counts": dict(counts)}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--freeze-sha256", required=True)
    cli.add_argument("--study-sha256", required=True)
    args = cli.parse_args()
    plan, old, source, obligations, notes, reader, receipt, previous, freeze = bind(independent=True)
    marker = admit(freeze, args.freeze_sha256)
    result = recorded(marker, args.study_sha256)
    check = audit(plan, old, source, obligations, notes, reader, receipt, previous, result, args.freeze_sha256)
    print(encode(check | {"study_sha256": args.study_sha256}).decode(), end="")
