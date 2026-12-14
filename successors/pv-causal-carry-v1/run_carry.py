"""Freeze and replay the minimum reduction of carried PV commitments."""

import argparse
from fractions import Fraction as Q
from functools import cache
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("pv-causal-tolerance-v1")
RECEIPT = OWNER / "docs/results/2026/11-26/pv-causal-tolerance-verification.json"
FILES = ("README.md", "protocol.json", "carry.py", "run_carry.py", "audit_carry.py", "tests/test_carry.py")

sys.path.insert(0, str(PARENT))
import run_tolerance as parent
from run_tolerance import digest, encode, need, read
sys.path.pop(0)

from carry import Stock, chronological, consecutive, invariant, least_reduction, replay


def bind(plan):
    need(digest(RECEIPT) == plan["parent_receipt_sha256"], "pinned daily tolerance receipt")
    receipt = read(RECEIPT)
    need(receipt["status"] == "PASS" and receipt["source"]["dataset_doi"] == plan["dataset_doi"], "same TalTech tape")
    for file, pin in receipt["files_sha256"].items():
        need(digest(OWNER / file) == pin, f"unchanged closing tolerance result {file}")
    design = read(PARENT / "protocol.json")
    parent.frozen(design, receipt["files_sha256"][f"successors/{PARENT.name}/freeze.json"])
    bound, _ = parent.bind(design)
    return bound, read(PARENT / "results/study.json")


def finite_plan(stock, runs):
    reserves, failures = chronological(stock, runs)
    return {"feasible": not failures, "blocking_handoffs": failures}, reserves


def repeatable_plan(stock):
    status = invariant(stock)
    floor = status["required_opening_units"]
    return status, {date: (floor, floor) for date in stock}


def stress_replay(runs, days, required, powers, original, grid, ceiling, arm, capacity, cap):
    u = grid.energy_units_per_Wh
    unit = grid.fraction_steps * grid.bins
    logs = {}
    for label in ("measured", "early_low", "early_high"):
        episodes = []
        for run in runs:
            stock = lower = required[run[0]][0]
            rows = []
            for date in run:
                floor, through = required[date]
                fact, level, _ = days[date]
                values, history = powers[date]
                blocks = original.day_blocks(values, history, grid, ceiling, arm, level)
                need(floor <= lower <= stock, "carried opening covers this date")
                sequence = ((v * unit for v in values) if label == "measured"
                            else parent.parent.concentrated(blocks, label == "early_high"))
                actual, ledger = replay(blocks, sequence, stock, capacity, cap, grid)
                worst = min(lower + fact.gain, fact.headroom)
                need(through <= worst <= actual, "guaranteed and observed midnight carryover")
                rows.append({"date": date, "guaranteed_opening_Wh": Q(lower, u), "guaranteed_closing_Wh": Q(worst, u), **ledger})
                stock, lower = actual, worst
            episodes.append(rows)
        logs[label] = episodes
    return logs


def arm_results(arm, gate, source, previous, runs):
    original, solver, summary, grid, ceiling, capacity, powers, archive = source
    cap = int(gate) * grid.power_units_per_W
    index = original.ARMS.index(arm)
    registered = archive["by_power_W"][gate][arm]["rows"]
    parent_rows = previous["by_gate"][gate][arm]["rows"]
    owned = {}
    for row, prior in zip(registered, parent_rows, strict=True):
        date = row["date"]
        baseline = row["common_per_day"]["basis_points"]
        need(baseline == prior["basis_points"] and date == prior["date"], "same fixed source service roster")
        tape = summary.summaries(*powers[date], grid, ceiling)[index]
        owned[date] = (baseline, tape)
    need(list(owned) == list(powers), "all frozen dates in their original order")
    u = grid.energy_units_per_Wh
    at_full = max(level for level, _ in owned.values())

    @cache
    def evaluate(reduction):
        facts = {}
        for date, (maximum, tape) in owned.items():
            level = max(0, maximum - reduction)
            raw = solver.evaluate(tape, level, cap, grid)
            band, flags = solver.limits(raw, cap, capacity)
            need(not flags and raw.replenishment >= 0, "each target at or below its frozen noncausal maximum")
            volume = sum(demand for demand, _ in tape) * level * grid.bins * grid.efficiency_den
            facts[date] = (Stock(*band, raw.replenishment), level, volume)
        return facts

    designs = {
        "chronological": (lambda stock: finite_plan(stock, runs), runs),
        "any_order": (repeatable_plan, [list(reversed(owned))]),
    }
    initial = evaluate(0)
    for date, fact, card in zip(owned, initial.values(), parent_rows, strict=True):
        need(list(fact[0][:2]) == card["support_units"][:2], f"unchanged daily bounds on {date}")
    output = {}
    for name, (method, sequence) in designs.items():
        @cache
        def choose(k):
            return method({date: fact[0] for date, fact in evaluate(k).items()})

        least = least_reduction(at_full, lambda r: choose(r)[0]["feasible"])
        certificate, reserve = choose(least)
        before = choose(least - 1)[0] if least else None
        need(certificate["feasible"] and (before is None or not before["feasible"]), "cross-midnight optimum with a rejected predecessor")
        trial = evaluate(least)
        baseline_energy = sum(card[2] for card in initial.values())
        served = sum(card[2] for card in trial.values())
        reported = {"minimum_reduction_basis_points": least, "original_target_certificate": choose(0)[0],
            "preceding_reduction_certificate": before, "optimal_certificate": certificate,
            "original_scheduled_delivery_Wh": Q(baseline_energy, u), "retained_scheduled_delivery_Wh": Q(served, u),
            "reduction_in_scheduled_delivery_Wh": Q(baseline_energy - served, u),
            "days": {date: {"basis_points": level, "stock_units": fact, "reserve_units": reserve[date],
                            "scheduled_delivery_Wh": Q(demand, u)} for date, (fact, level, demand) in trial.items()},
            "replay": stress_replay(sequence, trial, reserve, powers, original, grid, ceiling, arm, capacity, cap)}
        output[name] = reported
    need(output["chronological"]["minimum_reduction_basis_points"] <= output["any_order"]["minimum_reduction_basis_points"],
         "any-order service includes the registered chronology")
    return output


def analyze(plan, source, pin):
    bound, earlier = source
    runs = consecutive(bound[-2])
    need([len(r) for r in runs] == [1, 2, 10, 43], "the four complete chronological runs")
    by_gate = {gate: {arm: arm_results(arm, gate, bound, earlier, runs) for arm in bound[0].ARMS}
               for gate in bound[-1]["by_power_W"]}
    return {"version": plan["version"], "freeze_sha256": pin, "runs": runs, "excluded": bound[-1]["excluded"], "by_gate": by_gate}


def manifest(plan):
    return {"version": plan["version"], "before_first_robust_midnight_carry_scores": True,
            "files_sha256": {file: digest(HERE / file) for file in FILES}}


def frozen(plan, pin):
    p = HERE / "freeze.json"
    need(pin == digest(p) and read(p) == manifest(plan), "external pin and unchanged carry method")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("freeze", "capture", "replay"))
    parser.add_argument("--freeze-sha256")
    args = parser.parse_args()
    plan = read(HERE / "protocol.json")
    source = bind(plan)

    def store(path, value):
        data = encode(value)
        if args.action == "replay":
            need(path.read_bytes() == data, f"exact replay {path.name}")
        else:
            with path.open("xb") as handle:
                handle.write(data)

    if args.action == "freeze":
        store(HERE / "freeze.json", manifest(plan))
        print(digest(HERE / "freeze.json"))
        return
    pin = args.freeze_sha256
    frozen(plan, pin)
    path = HERE / "results"
    if args.action == "capture":
        path.mkdir()
    store(path / "first-attempt.json", {"exclusive": True, "freeze_sha256": pin})
    store(path / "study.json", analyze(plan, source, pin))
    print(json.dumps({"status": "PASS", "study_sha256": digest(path / "study.json")}))


if __name__ == "__main__":
    main()
