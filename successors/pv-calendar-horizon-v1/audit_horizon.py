"""Prove shorter runs safe by backward requirements; verify each failing path."""

import argparse
from collections import Counter
from datetime import date
from fractions import Fraction as Q
from itertools import pairwise

from run_horizon import admit, bind, encode, need, recorded


def safe_for(days, capacity, r, outgoing, length):
    required = [a for a, _, _ in days]
    for _ in range(length - 1):
        previous = []
        for (a, g, c), neighbors in zip(days, outgoing, strict=True):
            minimum_close = max(required[j] for j in neighbors) / r
            needed = max(a, minimum_close - g)
            if minimum_close > c or needed > capacity:
                return False
            previous.append(needed)
        required = previous
    return all(a <= capacity for a in required)


def verify_failure(card, daily, capacity, r, graph, horizon):
    path = card["profile_path"]
    n = card["first_failure_day"]
    need(type(n) is int and 2 <= n <= horizon and n == len(path)
         and all(type(i) is int and 0 <= i < len(daily) for i in path)
         and all(e in graph[d] for d, e in pairwise(path)), "valid shortest witness path")
    stock = capacity
    for profile in path[:-1]:
        a, gain, closing = daily[profile]
        need(stock >= a, "witness succeeds on each earlier day")
        close = stock + gain
        stock = r * (close if close <= closing else closing)
    last_minimum = daily[path[-1]][0]
    need(Q(card["failure_opening_Wh"]) == stock < last_minimum == Q(card["required_opening_Wh"]),
         "exact witness opening shortage")
    need(safe_for(daily, capacity, r, graph, n - 1), "all shorter runs succeed")
    return n


def prove_invariant(card, earlier, daily, capacity, r, graph):
    threshold = earlier["threshold"]
    need(threshold is not None and Q(card["parent_invariant_retention"]) == Q(threshold[1]) <= r,
         "valid inherited invariant endpoint")
    x = list(map(Q, earlier["opening_invariant_Wh"]))
    need(len(x) == len(daily) and all(a <= stock <= capacity
                                     for (a, _, _), stock in zip(daily, x, strict=True)),
         "all invariant stocks cover daily openings")
    offers = [r * min(stock + g, c) for stock, (_, g, c) in zip(x, daily, strict=True)]
    need(all(all(offers[d] >= x[e] for e in neighbors) for d, neighbors in enumerate(graph)),
         "every transition preserves the invariant")
    return sum(map(len, graph))


def audit(plan, inherited, output, pin):
    limit = plan["max_operating_days"]
    need(output["profile_dates"] == inherited["dates"] and output["study"] == plan["study"]
         and output["freeze_sha256"] == pin and output["max_operating_days"] == limit
         and set(output["by_efficiency"]) == set(plan["efficiencies"]), "complete pinned horizon report")
    dates = list(map(date.fromisoformat, output["profile_dates"]))
    lo, hi = plan["calendar_radius_endpoints_days"]
    graphs = {radius: [tuple(i for i, q in enumerate(dates) if abs((d - q).days) <= radius) for d in dates]
              for radius in range(lo, hi + 1)}
    capacity = Q(inherited["capacity_Wh"])
    counts = Counter()
    for eta, group in output["by_efficiency"].items():
        earlier = inherited["by_efficiency"][eta]
        daily = [tuple(map(Q, row)) for row in earlier["daily_maps_Wh"]]
        need(group.keys() == set(plan["retentions"]), "complete retention roster")
        for label, outcome in group.items():
            r = Q(label)
            cards = outcome["radii"]
            need(cards.keys() == {str(n) for n in graphs}, "complete radius roster")
            failed = {}
            for radius, graph in graphs.items():
                card = cards[str(radius)]
                status = card["status"]
                if status == "indefinite":
                    counts["invariant_edge_checks"] += prove_invariant(card, earlier["by_calendar_radius_days"][str(radius)],
                                                                       daily, capacity, r, graph)
                elif status == "finite_failure":
                    failed[radius] = verify_failure(card, daily, capacity, r, graph, limit)
                    counts["failing_path_days_verified"] += failed[radius]
                else:
                    need(status == "through_limit" and card["guaranteed_days"] == limit
                         and safe_for(daily, capacity, r, graph, limit), "finite guarantee through registered cutoff")
                counts[status] += 1
            by_horizon = {str(h): min((d for d, n in failed.items() if n <= h), default=None)
                          for h in plan["planning_horizons_days"]}
            need(outcome["first_radius_missing_horizon"] == by_horizon, "verified first failing radius for each horizon")
            counts["planning_horizons"] += len(by_horizon)
    return {"status": "PASS", "graph_cases": sum(counts[k] for k in ("finite_failure", "indefinite", "through_limit")),
            **counts}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freeze-sha256", required=True)
    parser.add_argument("--study-sha256", required=True)
    args = parser.parse_args()
    plan, inherited, freeze = bind()
    output = recorded(admit(freeze, args.freeze_sha256), args.study_sha256)
    details = audit(plan, inherited, output, args.freeze_sha256)
    print(encode(details | {"study_sha256": args.study_sha256}).decode(), end="")


if __name__ == "__main__":
    main()
