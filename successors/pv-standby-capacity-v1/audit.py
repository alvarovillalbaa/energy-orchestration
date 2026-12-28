"""Rebuild native block transfers and check the exact capacity boundaries."""

import argparse
from fractions import Fraction as Q
from itertools import product
import json

from run import HERE, admitted, need, read, replay_input


def backward(blocks, reserve=0):
    capacity = reserve
    for net, trough in reversed(blocks):
        capacity = max(capacity, -trough + reserve)
        reserve = max(-trough, reserve-net)
    return reserve, capacity


def reconstruct(tape, level, cap, grid, per_slot, end_debit):
    sequence = []
    max_draw = 0
    for demand, multiset, _ in tape:
        total = bottom = 0
        for value, count in multiset:
            target = demand*level
            withdrawal = max(target-value, 0)
            credit = min(cap,max(value-target, 0))
            net = count*(credit*grid.efficiency_num-withdrawal*grid.efficiency_den-per_slot)
            max_draw = max(max_draw, withdrawal)
            total += net
            bottom += min(net,0)
        sequence.append((total, bottom))
    sequence.append((-end_debit, -end_debit))
    prefix, drawdown = backward(sequence)
    suffix_gain = suffix_loss = 0
    for net, trough in reversed(sequence):
        suffix_loss = max(suffix_loss, -trough-suffix_gain)
        suffix_gain += net
    return sequence, (prefix, suffix_loss, suffix_gain, drawdown, max_draw)


def forward(capacity, stock, horizon, facts):
    if capacity < 0 or stock < 0 or stock > capacity:
        return False
    if horizon == 0:
        return True
    max_prefix = max(v[0] for v in facts.values())
    max_suffix = max(v[1] for v in facts.values())
    least_gain = min(v[2] for v in facts.values())
    max_drawdown = max(v[3] for v in facts.values())
    if capacity < max_drawdown:
        return False
    for _ in range(horizon):
        if stock < max_prefix:
            return False
        stock = min(stock + least_gain, capacity-max_suffix)
    return stock >= 0


def check_limiter(proof, bound, days, tail=None, horizon=None):
    need(proof["capacity_units"] == bound, "limiting requirement at claimed capacity")
    kind = proof["kind"]
    if kind == "zero":
        need(bound == 0 and proof["date"] is None, "zero capacity limiter")
    elif kind == "within_day_drawdown":
        need(days[proof["date"]][3] == bound, "attainable within-day capacity limit")
    elif kind == "suffix_and_next_reserve":
        following = tail[proof["date"]]
        need(proof["next_reserve_units"] == following and days[proof["date"]][1]+following == bound, "known handoff limit")
    elif kind == "suffix_and_arbitrary_reserve":
        reserve = proof["future_reserve_units"]
        need(proof["future_days"] == horizon-1 and days[proof["date"]][1]+reserve == bound, "arbitrary handoff limit")
        need(forward(bound,reserve,horizon-1,days) and
             (not reserve or not forward(bound,reserve-1,horizon-1,days)), "sharp future reserve")
    elif kind == "suffix_and_common_opening":
        reserve = proof["common_opening_units"]
        need(reserve == days[proof["next_opening_date"]][0] == max(v[0] for v in days.values()) and
             days[proof["date"]][1]+reserve == bound, "sharp invariant handoff limit")
    else:
        raise ValueError("unknown limiting requirement")


def check_sizing(outputs, facts, sequences, runs, cap, horizons):
    blocked = [day for day, row in facts.items() if row[4]>cap]
    need(outputs["power_infeasible_dates"] == blocked, "capacity cannot fix converter power")
    if blocked:
        need(outputs["chronological"] is None and outputs["arbitrary"] is None, "converter refusal retained")
        return None, None
    chronology = outputs["chronological"]
    openings = {}
    max_required = 0
    tails = {}
    for run in runs:
        required = 0
        for date in reversed(run):
            tails[date] = required
            required, capacity = backward(sequences[date], required)
            max_required = max(max_required, capacity)
        openings[run[0]] = required
    need(chronology["minimum_capacity_units"] == max_required and chronology["opening_by_run_start_units"] == openings,
         "independent exact chronology from all blocks")
    check_limiter(chronology["limiting_requirement"], max_required, facts, tail=tails)
    any_order = outputs["arbitrary"]
    need(sorted(map(int, any_order["bounded"])) == horizons, "every finite horizon retained")
    expected_extrema = [max(facts, key=lambda d: facts[d][0]), max(facts, key=lambda d: facts[d][1]),
                        min(facts, key=lambda d: facts[d][2]), max(facts, key=lambda d: facts[d][3])]
    need([any_order["earliest_extremal_dates"][k] for k in ("prefix","suffix","least_gain","drawdown")] == expected_extrema,
         "extremal input days")
    for days in horizons:
        record = any_order["bounded"][str(days)]
        size, start = record["minimum_capacity_units"], record["common_opening_units"]
        need(forward(size,start,days,facts) and (not size or not forward(size-1,size-1,days,facts)),
             "minimum capacity over all finite orderings")
        need(not start or not forward(size,start-1,days,facts), "least common finite opening")
        check_limiter(record["limiting_requirement"], size, facts, horizon=days)
    infinite = any_order["indefinite"]
    limited_by = min(row[2] for row in facts.values())
    if limited_by < 0:
        need(infinite["minimum_capacity_units"] is None and infinite["reason"] == "negative_repeated_day_gain" and
             facts[infinite["date"]][2] == limited_by and infinite["repeated_day_shortfall_units"] == -limited_by,
             "repeated negative gain prevents any finite capacity")
    else:
        capacity, start = infinite["minimum_capacity_units"], infinite["common_opening_units"]
        need(start == max(v[0] for v in facts.values()) and forward(capacity,start,2,facts) and
             (not capacity or not forward(capacity-1,capacity-1,2,facts)), "extremal two-day and invariant boundary")
        need(min(start+limited_by, capacity-max(v[1] for v in facts.values())) >= start, "invariant common opening")
        check_limiter(infinite["limiting_requirement"], capacity, facts)
    return max_required, infinite["minimum_capacity_units"]


def audit(plan, result, pin):
    source,daily,parent,_,base = admitted(plan, independent=True)
    _,_,_,grid,ceiling,capacity,archive,_ = source
    need(result["study"] == plan["study"] and result["freeze_sha256"] == pin and
         result["inherited_capacity_units"] == capacity and result["energy_units_per_Wh"] == grid.energy_units_per_Wh and
         result["power_units_per_W"] == grid.power_units_per_W and result["native_seconds"] == 10,
         "identity and physical units")
    need(result["runs"] == parent["runs"] and result["excluded"] == parent["excluded"], "preserved days and gaps")
    arms = list(product(plan["gates_W"],plan["summaries"],plan["standby_mW"],plan["placements"]))
    tapes = {summary: {d: list(base.raw_blocks(values,summary,ceiling,grid)) for d,values in archive.items()}
             for summary in plan["summaries"]}
    examined = old_checks = profiles = finite_horizons = 0
    horizons = plan["arbitrary_order_day_limits"]
    for case, (gate, summary, rate, placement) in zip(result["cases"],arms,strict=True):
        need(tuple(case[k] for k in ("gate_W","summary","standby_mW","placement")) == (gate,summary,rate,placement),
             "complete registered design")
        cap = int(gate)*grid.power_units_per_W
        levels = {row["date"]:row["basis_points"] for row in daily["by_gate"][gate][summary]["rows"]}
        each, final = base.bill(rate,placement,grid)
        retired = max(levels.values())
        need(case["all_service_removed_at_reduction_bp"] == retired, "zero-service anchor")
        anchors = set(plan["reductions_basis_points"])
        old = {}
        for order in ("chronological","any_order"):
            old[order] = parent["by_gate"][gate][summary][order][placement]["by_rate_mW"][str(rate)].get(
                "minimum_reduction_basis_points")
            anchors.add(retired if old[order] is None else old[order])
            if old[order]:
                anchors.add(old[order]-1)
        need(case["inherited_fixed_capacity_minimum_reductions_bp"] == old, "frozen capacity prior")
        least = case["any_finite_capacity_indefinite_minimum_reduction_bp"]
        anchors.add(retired if least is None else least)
        if least:
            anchors.add(least-1)
        need(set(map(int,case["anchors_by_reduction_bp"])) == anchors, "all registered and minimality anchors")

        calculated = {}
        for reduction in anchors:
            captured = case["anchors_by_reduction_bp"][str(reduction)]
            flows, daily_facts = {}, {}
            workload = 0
            for date, level in levels.items():
                retained = max(level-reduction,0)
                tape = tapes[summary][date]
                flows[date], daily_facts[date] = reconstruct(tape,retained,cap,grid,each,final)
                workload += retained * sum(demand*len(actual) for demand,_,actual in tape) * grid.efficiency_den
                profiles += 1
            need(Q(captured["scheduled_service_Wh"]) == Q(workload,grid.energy_units_per_Wh), "identical delivered target ledger")
            if reduction == 0:
                need(captured["day_fact_columns"] == ["prefix","suffix","gain","drawdown","discharge"] and
                     captured["by_date_integer_facts"] == {d:list(row) for d,row in daily_facts.items()},
                     "independently reconstructed original day facts")
            calculated[reduction] = check_sizing(captured,daily_facts,flows,result["runs"],cap,horizons)
            finite_horizons += len(horizons) if not captured["power_infeasible_dates"] else 0
            examined += 1

        if least is None:
            need(calculated[retired][1] is None, "even zero service fails indefinitely")
        else:
            need(calculated[least][1] is not None and (not least or calculated[least-1][1] is None),
                 "minimum derating with any finite capacity")
        for i, order in enumerate(("chronological","any_order")):
            threshold = old[order]
            if threshold is None:
                need(calculated[retired][i] is None or calculated[retired][i] > capacity, "zero-service parent denial")
            else:
                at = calculated[threshold][i]
                below = calculated[threshold-1][i] if threshold else None
                need(at is not None and at <= capacity and (below is None or below > capacity), "parent capacity crossing")
            old_checks += 1
    return {"case_roles":len(arms),"capacity_anchors":examined, "independent_day_envelopes":profiles,
            "fixed_capacity_parent_controls":old_checks,"finite_horizon_checks":finite_horizons}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freeze-sha256", required=True)
    parser.add_argument("--study-sha256", required=True)
    args = parser.parse_args()
    plan = read(HERE / "protocol.json")
    result = replay_input(plan, args.freeze_sha256, args.study_sha256)
    print(json.dumps(audit(plan,result,args.freeze_sha256),sort_keys=True))
