"""Verify the full-domain inverse with independently rebuilt day maps."""

import argparse
from fractions import Fraction as Q
from functools import cache

from run_full import admit, bind, encode, need, recorded
from audit_retention import ZERO, add, day_maps, openings, times


def empty_handoff(maps, runs, repeated):
    _, days = maps
    if days is None:
        return None
    if repeated:
        return [ZERO] if all(row[0] == ZERO for row in days) else None
    if any(days[i][0] != ZERO for first, last in runs for i in range(first + 1, last)):
        return None
    return [days[first][0] for first, _ in runs]


def audit(plan, base, old, scope, source, obligations, notes, reader, prior, saved, pin):
    grid, ceiling, stock, archive = source[3:7]
    dates = list(archive)
    blocks = 86400 // grid.seconds // grid.bins
    segments = [(i * blocks, (i + 1) * blocks) for i in range(len(dates))]
    runs = [(dates.index(run[0]), dates.index(run[-1]) + 1) for run in notes["runs"]]
    unit, capacity = grid.power_units_per_W, stock // grid.efficiency_den
    unit_wh = unit * (3600 // grid.seconds)
    need(Q(capacity, unit_wh) == Q(old["deliverable_capacity_Wh"]) and saved["study"] == plan["study"]
         and saved["freeze_sha256"] == pin and saved["retention_interval"] == plan["retention_interval"],
         "same unit interval and model identity")
    counts = {"full_domain_inverse_arms": 0, "exact_zero_retention_arms": 0,
              "lower_half_refinements": 0, "unchanged_upper_half_or_refused": 0,
              "independent_supplied_stocks": 0}
    need(set(saved["minimum_retention"]) == set(scope["gates_W"]), "all gates")
    for gate, arms in saved["minimum_retention"].items():
        need(set(arms) == set(scope["summaries"]), "all summary cohorts")
        gate_units = int(gate) * unit
        for summary, by_aux in arms.items():
            levels = {r["date"]: r["basis_points"] for r in obligations["by_gate"][gate][summary]["rows"]}
            tape = []
            power_refusal = False
            for date in dates:
                for lead, values, _ in reader.raw_blocks(archive[date], summary, ceiling, grid):
                    target = lead * levels[date]
                    block = [(min(gate_units, max(0, p - target)), max(0, target - p), n) for p, n in values]
                    need(sum(n for _, _, n in block) == grid.bins, "independent blocks preserve ticks")
                    power_refusal |= any(d > gate_units for _, d, _ in block)
                    tape.append(block)
            need(set(by_aux) == set(base["standby_W"]), "all standby arms")
            for aux, orders in by_aux.items():
                standby = Q(aux)

                @cache
                def maps(e):
                    return ((1, None) if power_refusal else day_maps(tape, segments, e, standby, unit, capacity))

                need(set(orders) == {"chronological", "any_order"}, "both order classes")
                for name, results in orders.items():
                    repeat = name == "any_order"
                    need(set(results) == set(base["efficiency_slices"]), "all reference efficiencies")
                    former = prior["frontiers"][gate][summary]["by_standby_W"][aux][name]["by_efficiency"]
                    for eta, row in results.items():
                        state = maps(Q(eta))
                        old_bracket = former[eta]
                        counts["full_domain_inverse_arms"] += 1
                        if old_bracket is None:
                            need(row is None and openings(state, runs, capacity, Q(1), repeat) is None,
                                 "unreachable at lossless midnight")
                            counts["unchanged_upper_half_or_refused"] += 1
                            continue
                        lower, upper = map(Q, row["bracket"])
                        need(0 <= lower <= upper <= 1, "ordered inverse bracket")
                        clipped = tuple(map(Q, old_bracket)) == (Q(1, 2), Q(1, 2))
                        if not clipped:
                            need(row["bracket"] == old_bracket, "unchanged original positive threshold")
                            counts["unchanged_upper_half_or_refused"] += 1
                        else:
                            need(upper <= Q(1, 2), "explore the previously censored half interval")
                            counts["lower_half_refinements"] += 1
                        if upper == 0:
                            reserves = empty_handoff(state, runs, repeat)
                            need(row["limiting_condition"] == "zero_feasible", "direct empty handoff")
                            counts["exact_zero_retention_arms"] += 1
                        else:
                            reserves = openings(state, runs, capacity, upper, repeat)
                            if repeat:
                                _, days = state
                                target = max(day[0] for day in days)
                                cap = min(d[2] for d in days)
                                gain = min(d[1] for d in days)
                                tests = (("capacity_handoff", cap), ("replenishment", add(target, gain)))
                                binding = [label for label, bound in tests if times(bound, upper) == target]
                                need(binding and row["limiting_condition"] == binding and lower == upper and target > ZERO,
                                     "exact limiting retention and positive demand")
                            else:
                                failed_open = (empty_handoff(state, runs, False) if lower == 0 else
                                               openings(state, runs, capacity, lower, False))
                                expected_rounds = (plan["lower_half_observed_bisections"] if clipped else
                                                   base["retention_bisections"])
                                need(failed_open is None and upper - lower == Q(1, 2 ** (1 + expected_rounds)),
                                     "tight independently tested bracket")
                                need(row["limiting_condition"] == ("lower_half" if clipped else "inherited"),
                                     "same inverse branch")
                        need(reserves is not None and list(map(Q, row["opening_Wh"])) ==
                             [Q(v[0], state[0] * unit_wh) for v in reserves], "exact supplied opening at upper endpoint")
                        counts["independent_supplied_stocks"] += len(reserves)
    return {"status": "PASS", **counts}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--freeze-sha256", required=True)
    cli.add_argument("--study-sha256", required=True)
    args = cli.parse_args()
    plan, base, old, scope, source, obligations, notes, reader, prior, meta = bind(independent=True)
    marker = admit(plan, meta, args.freeze_sha256)
    result = recorded(marker, args.study_sha256)
    check = audit(plan, base, old, scope, source, obligations, notes, reader, prior, result, args.freeze_sha256)
    print(encode(check | {"study_sha256": args.study_sha256}).decode(), end="")
