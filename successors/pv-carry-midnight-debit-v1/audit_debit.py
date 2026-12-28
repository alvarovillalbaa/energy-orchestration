"""Independently verify debit boundaries, service minima and native stock ledgers."""

import argparse
from datetime import date, timedelta
from fractions import Fraction as Q
from functools import cache
from itertools import groupby
import json
from math import floor
import sys

from run_debit import HERE, PARENT, bind, digest, encode, frozen, need, read

sys.path.insert(0, str(PARENT))
from audit_carry import build_day, explicit_tape, observed_band, replay_ledger
sys.path.pop(0)


def forward(names, stock, opening, debit):
    for i, day in enumerate(names):
        prefix, headroom, gain = stock[day]
        if opening < prefix:
            return False
        opening = min(opening + gain, headroom)
        if i + 1 < len(names):
            opening -= debit
            if opening < 0:
                return False
    return True


def formal_opening(names, stock, debit):
    reserve = prefix_gain = 0
    for i, day in enumerate(names):
        reserve = max(reserve, stock[day][0] + i * debit - prefix_gain)
        prefix_gain += stock[day][2]
    return reserve


def finite_certificate(stock, runs, capacity, debit):
    feasible = all(forward(run, stock, capacity, debit) for run in runs)
    reserves, failures = {}, []
    for run in runs:
        for i, day in enumerate(run):
            reserve = formal_opening(run[i:], stock, debit)
            closing = formal_opening(run[i + 1:], stock, debit) + debit if i + 1 < len(run) else 0
            ceiling = stock[day][1]
            if closing > ceiling:
                failures.append({"date": day, "needed_terminal_units": closing, "reachable_terminal_floor_units": ceiling})
            if feasible:
                need(forward(run[i:], stock, reserve, debit) and
                     (reserve == 0 or not forward(run[i:], stock, reserve - 1, debit)), "minimum suffix stock")
            reserves[day] = (reserve, closing)
    need(feasible == (not failures), "full initial stock and seam obstructions agree")
    return {"feasible": feasible, "blocking_handoffs": failures}, reserves


def repeat_certificate(stock, capacity, debit):
    reserve = max(row[0] for row in stock.values())
    ceiling = min(row[1] for row in stock.values())
    recharge = min(row[2] for row in stock.values())
    opening_days = [d for d, row in stock.items() if row[0] == reserve]
    terminal_days = [d for d, row in stock.items() if row[1] == ceiling]
    weak_days = [d for d, row in stock.items() if row[2] < debit]
    keeps_reserve = all(min(reserve + gain, headroom) - debit >= reserve for _, headroom, gain in stock.values())
    if ceiling < reserve + debit:
        need(not forward([terminal_days[0], opening_days[0]], stock, capacity, debit), "two-profile obstruction")
    if weak_days:
        prefix, _, gain = stock[weak_days[0]]
        deficit = debit - gain
        paid_links = (capacity - prefix) // deficit + 1
        need(capacity - paid_links * deficit < prefix, "repeating a weak profile exhausts its prefix stock")
    return {"feasible": keeps_reserve, "required_opening_units": reserve,
            "lowest_reachable_terminal_floor_units": ceiling, "lowest_daily_gain_units": recharge,
            "weak_recharge_dates": weak_days, "opening_dates": opening_days, "terminal_dates": terminal_days}, dict.fromkeys(stock, (reserve, reserve + debit))


def check_frontier(card, kind, stock, runs, capacity, unit):
    def valid(debit):
        if kind == "chronological":
            return all(forward(run, stock, capacity, debit) for run in runs)
        return repeat_certificate(stock, capacity, debit)[0]["feasible"]

    limit = card["max_debit_units"]
    if limit is None:
        need(card["max_debit_Wh"] is None and not valid(0), "zero debit also fails")
    else:
        need(limit >= 0 and Q(card["max_debit_Wh"]) == Q(limit, unit) and
             valid(limit) and not valid(limit + 1), "exact adjacent lattice debit frontier")
    if kind == "chronological":
        first, last = (card["binding"][k] for k in ("earlier", "later"))
        run = next(run for run in runs if first in run)
        start, end = run.index(first), run.index(last)
        seams = card["binding"]["midnight_links"]
        need(end - start == seams > 0, "binding debit spans admitted links")
        net = stock[first][1] + sum(stock[d][2] for d in run[start + 1:end]) - stock[last][0]
        raw = Q(card["limiting_rate_units"])
        need(raw == Q(net, seams) and (limit == floor(raw) if raw >= 0 else limit is None), "binding rational pair rate")
        if raw >= 0:
            need(valid(raw), "exact rational debit attainable")
    else:
        prefix = max(row[0] for row in stock.values())
        seam, recharge = min(row[1] - prefix for row in stock.values()), min(row[2] for row in stock.values())
        label = "recharge" if recharge < seam else "handoff" if seam < recharge else "both"
        need((card["handoff_margin_units"], card["recharge_margin_units"], card["binding"]) == (seam, recharge, label),
             "independent stock and daily recharge margins")


def check_ledgers(saved, paths, stock, reserves, tapes, known, debit, capacity, cap, grid, stats, stress):
    need(set(saved) == ({"measured", "early_low", "early_high"} if stress else {"measured"}), "registered witness paths")
    u = grid.energy_units_per_Wh
    scale = grid.fraction_steps * grid.bins
    for label, episodes in saved.items():
        for data, run in zip(episodes, paths, strict=True):
            actual = guarantee = reserves[run[0]][0]
            for i, (day, row) in enumerate(zip(run, data, strict=True)):
                blocks = tapes[day]
                pv = ((v * scale for v in known[day][0]) if label == "measured" else
                      explicit_tape(blocks, grid.bins, label == "early_high"))
                closing, ledger = replay_ledger(blocks, pv, actual, capacity, cap, grid)
                _, headroom, gain = stock[day]
                guaranteed_close = min(guarantee + gain, headroom)
                paid = debit if i + 1 < len(run) else 0
                need(actual >= guarantee >= reserves[day][0] and closing >= guaranteed_close >= max(paid, reserves[day][1]),
                     "reserves and full debit financed by arrival stock")
                actual, guarantee = closing - paid, guaranteed_close - paid
                expected = {"date": day, "guaranteed_stock_before_debit_Wh": Q(guaranteed_close, u), "debit_Wh": Q(paid, u),
                            "stock_after_debit_Wh": Q(actual, u), **ledger}
                need(row == json.loads(encode(expected)), "exact native ledger and next opening")
                stats["day_ledgers"] += 1
                stats["paid_midnights"] += bool(paid)


def check_arm(arms, prior, baseline, gate, arm, runs, tags, source, stats):
    _, _, _, grid, ceiling, capacity, known, _ = source
    unit = grid.energy_units_per_Wh
    cap = int(gate) * grid.power_units_per_W

    @cache
    def values(reduction):
        stock, tapes, energy = {}, {}, Q(0)
        for d, level in baseline.items():
            tape, amount = build_day(*known[d], max(0, level - reduction), arm, ceiling, grid)
            band, tail = observed_band(tape, cap, capacity, grid)
            stock[d], tapes[d] = (*band, tail[0][0]), tape
            energy += amount
        return stock, tapes, energy

    need(set(arms) == {"chronological", "any_order"}, "both modeled ordering obligations")
    for kind, result in arms.items():
        def certificate(stock, debit):
            if kind == "chronological":
                return finite_certificate(stock, runs, capacity, debit)
            return repeat_certificate(stock, capacity, debit)

        zero = result["zero_debit_optimum_basis_points"]
        need(zero == prior[kind]["minimum_reduction_basis_points"], "inherited zero-debit optimum")
        for key, reduction in (("original_target_debit_frontier", 0), ("zero_debit_optimum_frontier", zero)):
            check_frontier(result[key], kind, values(reduction)[0], runs, capacity, unit)
            stats["frontiers"] += 1
        for d, facts in values(zero)[0].items():
            need(list(facts) == prior[kind]["days"][d]["stock_units"], "independent inherited bounds parity")
        cases = result["by_debit_Wh"]
        need(cases.keys() == set(tags), "all preregistered debit levels")
        for tag, row in cases.items():
            debit = row["debit_units"]
            need(Q(tag) * unit == debit, "registered exact loss units")
            if not row["feasible"]:
                failure, _ = certificate(values(max(baseline.values()))[0], debit)
                need(row["zero_service_certificate"] == failure and not failure["feasible"], "zero-service infeasibility")
                stats["infeasible_debits"] += 1
                continue
            reduction = row["minimum_reduction_basis_points"]
            need(zero <= reduction <= max(baseline.values()) and (debit or reduction == zero) and
                 row["additional_reduction_vs_zero_debit_basis_points"] == reduction - zero, "registered reduction domain and zero parity")
            stock, tapes, delivery = values(reduction)
            optimum, reserves = certificate(stock, debit)
            need(row["certificate"] == optimum and optimum["feasible"] and
                 row["reserve_by_date_units"] == {d: list(x) for d, x in reserves.items()}, "independent exact stock requirements")
            if reduction:
                previous, _ = certificate(values(reduction - 1)[0], debit)
                need(row["preceding_reduction_certificate"] == previous and not previous["feasible"], "one less basis point rejected")
                stats["predecessors_rejected"] += 1
            else:
                need(row["preceding_reduction_certificate"] is None, "zero is minimal")
            before = values(0)[2]
            need([Q(row[key]) for key in ("original_delivery_Wh", "retained_delivery_Wh", "reduction_in_delivery_Wh")] ==
                 [before, delivery, before - delivery], "independent scheduled AC delivery")
            if debit:
                sequence = runs if kind == "chronological" else [list(reversed(known))]
                check_ledgers(row["replay"], sequence, stock, reserves, tapes, known, debit, capacity, cap, grid, stats, tag == "1")
            else:
                need(row["replay"] is None, "zero-debit traces come from the parent")
            stats["optima"] += 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freeze-sha256", required=True)
    args = parser.parse_args()
    plan = read(HERE / "protocol.json")
    frozen(plan, args.freeze_sha256)
    source, daily, past = bind(plan)
    path = HERE / "results/study.json"
    result = read(path)
    known = source[6]
    runs = [[d for _, d in block] for _, block in groupby(enumerate(known), key=lambda row: date.fromisoformat(row[1]) - timedelta(days=row[0]))]
    need(read(path.with_name("first-attempt.json")) == {"exclusive": True, "freeze_sha256": args.freeze_sha256} and
         (result["version"], result["freeze_sha256"], result["excluded"], result["runs"]) ==
         (plan["version"], args.freeze_sha256, past["excluded"], runs), "pinned first run and independently reconstructed chronology")
    stats = dict.fromkeys(("frontiers", "optima", "predecessors_rejected", "infeasible_debits", "day_ledgers", "paid_midnights"), 0)
    need(result["by_gate"].keys() == past["by_gate"].keys(), "same converter gates")
    for gate, arms in result["by_gate"].items():
        need(arms.keys() == past["by_gate"][gate].keys(), "same exact summary arms")
        for arm, designs in arms.items():
            baseline = {row["date"]: row["basis_points"] for row in daily["by_gate"][gate][arm]["rows"]}
            need(list(baseline) == list(known), "complete fixed roster")
            check_arm(designs, past["by_gate"][gate][arm], baseline, gate, arm, runs, plan["debit_Wh"], source, stats)
    need(stats["frontiers"] == 16 and stats["optima"] + stats["infeasible_debits"] == 40, "complete registered analysis")
    print(json.dumps({"status": "PASS", "study_sha256": digest(path), **stats}, sort_keys=True))


if __name__ == "__main__":
    main()
