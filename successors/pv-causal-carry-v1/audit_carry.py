"""Audit cross-midnight commitments, reserve brackets and exact dispatch."""

import argparse
from datetime import date, timedelta
from fractions import Fraction as Q
from functools import cache
from itertools import accumulate, groupby
import json
import sys

from run_carry import HERE, bind, digest, encode, frozen, need, parent, read

sys.path.insert(0, str(parent.parent.FIRST))
from audit_causal import explicit_tape, observed_band
sys.path.pop(0)


def build_day(values, history, level, arm, ceiling, grid):
    scale = grid.fraction_steps * grid.bins
    budget, delivery = sum(history), 0
    tape = []
    for i in range(0, len(values), grid.bins):
        observed = values[i:i + grid.bins]
        lo, hi = (min(observed), max(observed)) if arm == "mean_and_extrema" else (0, ceiling)
        target = budget * level
        budget = sum(observed)
        tape.append((budget * scale, lo * scale, hi * scale, target))
        delivery += target
    return tape, Q(delivery * grid.bins * grid.efficiency_den, grid.energy_units_per_Wh)


def minimum_without_capacity(names, stock):
    gain_to_open = list(accumulate((stock[day][2] for day in names), initial=0))
    return max((stock[d][0] - n for d, n in zip(names, gain_to_open)), default=0)


def forward(names, stock, opening):
    for d in names:
        prefix, headroom, gain = stock[d]
        if opening < prefix:
            return False
        opening = min(opening + gain, headroom)
    return True


def check_chronological(saved, days, runs, capacity):
    trials = {}
    obstructions = []
    for run in runs:
        chain_feasible = forward(run, days, capacity)
        for i, d in enumerate(run):
            formal = minimum_without_capacity(run[i:], days)
            next_open = minimum_without_capacity(run[i + 1:], days)
            trials[d] = (formal, next_open)
            if next_open > days[d][1]:
                obstructions.append({"date": d, "needed_terminal_units": next_open,
                                     "reachable_terminal_floor_units": days[d][1]})
                need(not forward(run[i + 1:], days, days[d][1]), "unavoidable cross-day stock obstruction")
            if chain_feasible:
                need(forward(run[i:], days, formal) and (formal == 0 or not forward(run[i:], days, formal - 1)),
                     "least robust suffix opening independently verified")
    result = all(forward(run, days, capacity) for run in runs)
    need(saved == {"feasible": result, "blocking_handoffs": obstructions} and result == (not obstructions),
         "independent full-battery forward verdict and exact seam obstructions")
    return result, trials


def check_any_order(saved, days, capacity):
    reserve = saved["required_opening_units"]
    limit = saved["lowest_reachable_terminal_floor_units"]
    need(all(a <= reserve and b >= limit and c >= 0 for a, b, c in days.values()), "common reserve and limiting terminal data")
    first = [day for day, (a, _, _) in days.items() if a == reserve]
    last = [day for day, (_, b, _) in days.items() if b == limit]
    need(first and last and first == saved["opening_dates"] and last == saved["terminal_dates"], "attaining reserve and terminal profiles")
    keeps = all(min(reserve + c, b) >= reserve for _, b, c in days.values())
    need(saved["feasible"] == keeps, "direct stationary stock test")
    if not keeps:
        need(not forward([last[0], first[0]], days, capacity), "two-day counterexample to arbitrary order")
    return keeps, dict.fromkeys(days, (reserve, reserve))


def replay_ledger(tape, observations, stock, capacity, cap, grid):
    initial = stock
    low = high = stock
    charged = used = loss = 0
    path = iter(observations)
    for budget, lo, hi, target in tape:
        for _ in range(grid.bins):
            p = next(path)
            budget -= p
            need(lo <= p <= hi, "independent PV observation fits summary")
            demand, extra = max(0, target - p), max(0, p - target)
            d = demand * grid.efficiency_den
            need(demand <= cap and d <= stock, "mandatory service at the native slot")
            available = min(extra, cap) * grid.efficiency_num
            gain = min(capacity - stock + d, available)
            stock = stock - d + gain
            charged += gain
            used += d
            loss += extra * grid.efficiency_num - gain
            low, high = min(stock, low), max(stock, high)
        need(budget == 0, "native observations close the block budget")
    need(next(path, None) is None and stock + used == initial + charged, "complete ledger and native timeline")
    u = grid.energy_units_per_Wh
    return stock, {"opening_Wh": Q(initial, u), "closing_Wh": Q(stock, u), "lowest_Wh": Q(low, u), "peak_Wh": Q(high, u),
            "charged_Wh": Q(charged, u), "withdrawn_Wh": Q(used, u),
            "curtailed_ac_Wh": Q(loss * grid.efficiency_den, u * grid.efficiency_num)}


def check_replay(saved, runs, stock, reserve, known, tape, cap, capacity, grid, stats):
    need(set(saved) == {"measured", "early_low", "early_high"}, "all three stress paths")
    for label, rows in saved.items():
        for entries, run in zip(rows, runs, strict=True):
            actual = theoretical = reserve[run[0]][0]
            for row, day in zip(entries, run, strict=True):
                blocks = tape[day]
                scale = grid.fraction_steps * grid.bins
                sequence = ((x * scale for x in known[day][0]) if label == "measured"
                            else explicit_tape(blocks, grid.bins, label == "early_high"))
                close, ledger = replay_ledger(blocks, sequence, actual, capacity, cap, grid)
                _, headroom, gain = stock[day]
                ending = min(theoretical + gain, headroom)
                need(actual >= theoretical >= reserve[day][0] and close >= ending >= reserve[day][1],
                     "no reset across a registered seam")
                need(row == json.loads(encode({"date": day, "guaranteed_opening_Wh": Q(theoretical, grid.energy_units_per_Wh),
                    "guaranteed_closing_Wh": Q(ending, grid.energy_units_per_Wh), **ledger})), "exact causal midnight ledger")
                stats["day_ledgers"] += 1
                actual, theoretical = close, ending
            stats["midnight_links"] += len(run) - 1


def check_designs(arms, gate, arm, baseline, runs, grid, ceiling, capacity, known, stats):
    cap = int(gate) * grid.power_units_per_W

    @cache
    def evaluated(reduction):
        facts, traces, use = {}, {}, {}
        for day, original in baseline.items():
            tape, energy = build_day(*known[day], max(0, original - reduction), arm, ceiling, grid)
            band, future = observed_band(tape, cap, capacity, grid)
            facts[day] = (*band, future[0][0])
            traces[day], use[day] = tape, energy
        return facts, traces, use

    need(set(arms) == {"chronological", "any_order"}, "both midnight obligations")
    for name, result in arms.items():
        chosen = result["minimum_reduction_basis_points"]
        need(0 <= chosen <= max(baseline.values()), "registered service reduction domain")

        def certificate(key, reduction):
            saved = result[key]
            facts = evaluated(reduction)[0]
            if name == "chronological":
                return check_chronological(saved, facts, runs, capacity)
            return check_any_order(saved, facts, capacity)

        certificate("original_target_certificate", 0)
        passed, reserve = certificate("optimal_certificate", chosen)
        need(passed, "optimal reduction serves the registered obligation")
        if chosen:
            valid, _ = certificate("preceding_reduction_certificate", chosen - 1)
            need(not valid, "one basis point less rejected by independent test")
            stats["positive_predecessor_rejections"] += 1
        else:
            need(result["preceding_reduction_certificate"] is None, "zero cannot be reduced")

        stock, tapes, amounts = evaluated(chosen)
        ids = result["days"]
        before, after = sum(evaluated(0)[2].values()), sum(amounts.values())
        need([Q(result[k]) for k in ("original_scheduled_delivery_Wh", "retained_scheduled_delivery_Wh",
                                     "reduction_in_scheduled_delivery_Wh")] == [before, after, before - after],
             "independent AC delivery aggregation")
        need(ids.keys() == baseline.keys(), "complete daily stock envelopes")
        for d, card in ids.items():
            need(card["basis_points"] == max(0, baseline[d] - chosen) and tuple(card["stock_units"]) == stock[d] and
                 tuple(card["reserve_units"]) == reserve[d] and Q(card["scheduled_delivery_Wh"]) == amounts[d],
                 "exact day delivery and stock certificate")
        sequence = runs if name == "chronological" else [list(reversed(known))]
        check_replay(result["replay"], sequence, stock, reserve, known, tapes, cap, capacity, grid, stats)
        stats["armed_optima"] += 1


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--freeze-sha256", required=True)
    args = p.parse_args()
    plan = read(HERE / "protocol.json")
    frozen(plan, args.freeze_sha256)
    (_, _, _, grid, ceiling, capacity, known, upper), parent = bind(plan)
    folder = HERE / "results"
    path = folder / "study.json"
    j = read(path)
    need(read(folder / "first-attempt.json") == {"exclusive": True, "freeze_sha256": args.freeze_sha256} and
         (j["version"], j["freeze_sha256"], j["excluded"]) == (plan["version"], args.freeze_sha256, upper["excluded"]),
         "same protocol and six exclusions")
    runs = [[name for _, name in group] for _, group in groupby(
        enumerate(known), key=lambda row: date.fromisoformat(row[1]) - timedelta(days=row[0]))]
    need(j["runs"] == runs and j["by_gate"].keys() == parent["by_gate"].keys(), "both gates and four verified observed runs")
    stats = dict.fromkeys(("day_ledgers", "midnight_links", "positive_predecessor_rejections", "armed_optima"), 0)
    for gate, arms in j["by_gate"].items():
        need(arms.keys() == parent["by_gate"][gate].keys(), "both information arms")
        for arm, values in arms.items():
            baseline = {row["date"]: row["basis_points"] for row in parent["by_gate"][gate][arm]["rows"]}
            need(list(baseline) == list(known), "same benchmark and calendar")
            check_designs(values, gate, arm, baseline, runs, grid, ceiling, capacity, known, stats)
    need(stats["armed_optima"] == 8 and stats["day_ledgers"] == 1344, "complete optimal policies and trajectories")
    print(json.dumps({"status": "PASS", "study_sha256": digest(path), **stats}, sort_keys=True))


if __name__ == "__main__":
    main()
