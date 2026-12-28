"""Freeze, capture and replay PV service with equal-energy standby placements."""

import argparse
from fractions import Fraction as Q
from functools import cache
import json
from pathlib import Path
import sys

from standby import envelope, expense, lattice_minimum, measured_day

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("pv-carry-midnight-debit-v1")
RECEIPT = OWNER / "docs/results/2026/11-26/pv-carry-midnight-debit-verification.json"
FILES = ("README.md", "protocol.json", "standby.py", "run_standby.py", "audit_standby.py", "tests/test_standby.py")
sys.path.insert(0, str(PARENT))
import run_debit as ancestor
from run_debit import digest, encode, need, read
sys.path.pop(0)


def bind(plan):
    need(digest(RECEIPT) == plan["midnight_receipt_sha256"], "pinned midnight debit receipt")
    receipt = read(RECEIPT)
    need(receipt["status"] == "PASS" and receipt["source"]["dataset_doi"] == plan["dataset_doi"],
         "accepted TalTech archive and converter model")
    for name, pin in receipt["files_sha256"].items():
        need(digest(OWNER / name) == pin, f"unchanged midnight debit artifact {name}")
    older = read(PARENT / "protocol.json")
    freeze = PARENT / "freeze.json"
    ancestor.frozen(older, digest(freeze))
    source, daily, carry = ancestor.bind(older)
    outcomes = read(PARENT / "results/study.json")
    need(outcomes["freeze_sha256"] == digest(freeze) and outcomes["runs"] == carry["runs"], "same observed runs")
    return source, daily, outcomes


def assess(days, runs, order, cap, capacity):
    invalid = {}
    for date, fact in days.items():
        reasons = []
        if fact.discharge > cap:
            reasons.append("converter_discharge")
        if fact.drawdown > capacity:
            reasons.append("stock_drawdown")
        if reasons:
            invalid[date] = reasons
    if invalid:
        return {"feasible": False, "invalid_day_profiles": invalid, "carried": None}, None
    stock = {d: ancestor.Stock(*e[:3]) for d, e in days.items()}
    carried, reserve = ancestor.finite(stock, runs, 0) if order == "chronological" else ancestor.repeatable(stock, 0)
    return {"feasible": carried["feasible"], "invalid_day_profiles": {}, "carried": carried}, reserve


def ledger(source, levels, days, reserves, runs, arm, cap, placement, rate):
    original, _, _, grid, ceiling, capacity, data, _ = source
    tags = "measured", "early_low", "early_high"
    wh = grid.energy_units_per_Wh
    tapes = {date: original.day_blocks(values, history, grid, ceiling, arm, levels[date])
             for date, (values, history) in data.items()}
    result = {}
    unit = grid.fraction_steps * grid.bins
    for tag in tags:
        episodes = []
        for run in runs:
            real = guaranteed = reserves[run[0]][0]
            records = []
            for date in run:
                values, _ = data[date]
                blocks = tapes[date]
                each, at_end = expense(rate, placement, len(values), grid)
                available = (p * unit for p in values) if tag == "measured" else (
                    ancestor.inherited.parent.parent.concentrated(blocks, tag == "early_high"))
                need(reserves[date][0] <= guaranteed <= real, "carried guaranteed opening meets today's requirement")
                real, report = measured_day(blocks, available, real, capacity, cap, grid, each, at_end)
                f = days[date]
                guaranteed = min(guaranteed + f.gain, f.headroom)
                need(reserves[date][1] <= guaranteed <= real, "measured closing respects the robust carry certificate")
                records.append({"date": date, "guaranteed_closing_Wh": Q(guaranteed, wh), **report})
            episodes.append(records)
        result[tag] = episodes
    return result


def evaluate(plan, source, daily, prior, gate, arm):
    original, _, summary, grid, ceiling, capacity, data, _ = source
    runs = prior["runs"]
    cap = int(gate) * grid.power_units_per_W
    arm_index = original.ARMS.index(arm)
    base = {r["date"]: r["basis_points"] for r in daily["by_gate"][gate][arm]["rows"]}
    need(list(data) == list(base) and all(len(values) == 8640 for values, _ in data.values()) and grid.seconds == 10,
         "all original complete dates and ten-second slots")
    all_tapes = {d: summary.summaries(*raw, grid, ceiling)[arm_index] for d, raw in data.items()}
    demand = {d: sum(t for t, _ in v) * grid.bins * grid.efficiency_den for d, v in all_tapes.items()}
    original_delivery = sum(base[d] * demand[d] for d in data)
    hi = max(base.values())
    wh = grid.energy_units_per_Wh

    @cache
    def facts(reduction, each, end):
        return {d: envelope(tape, max(0, base[d] - reduction), cap, capacity, each, end,
                            grid.efficiency_num, grid.efficiency_den) for d, tape in all_tapes.items()}

    answer = {}
    for order in ("chronological", "any_order"):
        primary = plan["primary"] == {"gate_W": gate, "arm": arm, "order": order}
        zero = prior["by_gate"][gate][arm][order]["zero_debit_optimum_basis_points"]
        answer[order] = {}
        for placement in plan["placements"]:
            by_rate = {}
            for rate in plan["standby_mW"]:
                each, end = expense(rate, placement, 8640, grid)

                def checked(r):
                    return assess(facts(r, each, end), runs, order, cap, capacity)

                reduction = lattice_minimum(hi, lambda r: checked(r)[0]["feasible"])
                if reduction is None:
                    by_rate[str(rate)] = {"feasible": False, "zero_service_certificate": checked(hi)[0]}
                    continue
                at, stock = checked(reduction)
                before = checked(reduction - 1)[0] if reduction else None
                need(at["feasible"] and (before is None or not before["feasible"]) and reduction >= zero and
                     (rate != 0 or reduction == zero), "minimum lattice reduction and zero-loss parity")
                levels = {d: max(0, orig - reduction) for d, orig in base.items()}
                served = sum(demand[d] * levels[d] for d in levels)
                row = {"feasible": True, "minimum_reduction_basis_points": reduction,
                       "lost_ac_delivery_Wh": Q(original_delivery - served, wh),
                       "additional_reduction_vs_zero_basis_points": reduction - zero,
                       "certificate": at, "preceding_certificate": before}
                if primary and rate == 1000:
                    row["witnesses"] = ledger(source, levels, facts(reduction, each, end), stock,
                                               runs, arm, cap, placement, rate)
                by_rate[str(rate)] = row
            card = {"by_rate_mW": by_rate}
            if primary:
                def supported(rate):
                    each, end = expense(rate, placement, 8640, grid)
                    return assess(facts(0, each, end), runs, order, cap, capacity)[0]

                upper = max(plan["standby_mW"])
                first_bad = lattice_minimum(upper, lambda r: not supported(r)["feasible"])
                limit = upper if first_bad is None else first_bad - 1
                need(limit >= 0 and supported(limit)["feasible"], "original target retains its zero-rate anchor")
                card["original_target_frontier"] = {"maximum_mW": limit, "censored_at_cap": first_bad is None,
                                                    "at_boundary": supported(limit),
                                                    "next_mW": supported(first_bad) if first_bad is not None else None}
            answer[order][placement] = card
    return answer


def study(plan, bound, pin):
    source, daily, prior = bound
    return {"version": plan["version"], "freeze_sha256": pin, "runs": prior["runs"], "excluded": prior["excluded"],
            "by_gate": {g: {a: evaluate(plan, source, daily, prior, g, a) for a in source[0].ARMS} for g in prior["by_gate"]}}


def manifest(plan):
    return {"version": plan["version"], "before_first_standby_study": True,
            "files_sha256": {name: digest(HERE / name) for name in FILES}}


def frozen(plan, pin):
    path = HERE / "freeze.json"
    need(pin == digest(path) and read(path) == manifest(plan), "external pin and unchanged standby method")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("freeze", "capture", "replay"))
    parser.add_argument("--freeze-sha256")
    args = parser.parse_args()
    plan = read(HERE / "protocol.json")
    source = bind(plan)

    def save(path, value):
        body = encode(value)
        if args.action == "replay":
            need(path.read_bytes() == body, f"byte-identical {path.name}")
        else:
            with path.open("xb") as handle:
                handle.write(body)

    if args.action == "freeze":
        path = HERE / "freeze.json"
        save(path, manifest(plan))
        print(digest(path))
        return
    pin = args.freeze_sha256
    frozen(plan, pin)
    out = HERE / "results"
    if args.action == "capture":
        out.mkdir()
    save(out / "first-attempt.json", {"freeze_sha256": pin, "exclusive": True})
    path = out / "study.json"
    save(path, study(plan, source, pin))
    print(json.dumps({"status": "PASS", "study_sha256": digest(path)}))


if __name__ == "__main__":
    main()
