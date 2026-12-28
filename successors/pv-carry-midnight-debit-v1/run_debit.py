"""Freeze and replay fixed midnight debit sensitivity for carried PV stock."""

import argparse
from fractions import Fraction as Q
from functools import cache
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("pv-causal-carry-v1")
RECEIPT = OWNER / "docs/results/2026/11-26/pv-causal-carry-verification.json"
FILES = ("README.md", "protocol.json", "debit.py", "run_debit.py", "audit_debit.py", "tests/test_debit.py")

sys.path.insert(0, str(PARENT))
import run_carry as inherited
from run_carry import digest, encode, need, read
sys.path.pop(0)

from carry import Stock, least_reduction, replay
from debit import finite, finite_limit, repeatable, repeated_limit


def bind(plan):
    need(digest(RECEIPT) == plan["parent_receipt_sha256"], "pinned carry receipt")
    receipt = read(RECEIPT)
    need(receipt["status"] == "PASS" and receipt["source"]["dataset_doi"] == plan["dataset_doi"], "same TalTech projection")
    for file, pin in receipt["files_sha256"].items():
        need(digest(OWNER / file) == pin, f"unchanged carry result {file}")
    design = read(PARENT / "protocol.json")
    inherited.frozen(design, receipt["files_sha256"][f"successors/{PARENT.name}/freeze.json"])
    bound, daily = inherited.bind(design)
    return bound, daily, read(PARENT / "results/study.json")


def project_frontier(day_facts, runs, kind, grid):
    card = finite_limit(day_facts, runs) if kind == "chronological" else repeated_limit(day_facts)
    limit = card["max_debit_units"]
    return card | {"max_debit_Wh": Q(limit, grid.energy_units_per_Wh) if limit is not None else None}


def ledgers(paths, trial, requirements, source, arm, cap, loss, stress):
    original, _, _, grid, ceiling, capacity, data, _ = source
    scale = grid.fraction_steps * grid.bins
    u = grid.energy_units_per_Wh
    output = {}
    for tag in (("measured", "early_low", "early_high") if stress else ("measured",)):
        episodes = []
        for run in paths:
            actual = guarantee = requirements[run[0]][0]
            records = []
            for i, day in enumerate(run):
                sp, level, _ = trial[day]
                at_least, through = requirements[day]
                values, midnight = data[day]
                blocks = original.day_blocks(values, midnight, grid, ceiling, arm, level)
                tape = ((v * scale for v in values) if tag == "measured" else
                        inherited.parent.parent.concentrated(blocks, tag == "early_high"))
                need(at_least <= guarantee <= actual, "carried reserve fits today's target")
                closing, record = replay(blocks, tape, actual, capacity, cap, grid)
                worst = min(guarantee + sp.gain, sp.headroom)
                debit = loss if i + 1 < len(run) else 0
                need(worst >= debit and through <= worst <= closing, "entire debit supported before the next opening")
                actual, guarantee = closing - debit, worst - debit
                records.append({"date": day, "guaranteed_stock_before_debit_Wh": Q(worst, u), "debit_Wh": Q(debit, u),
                                "stock_after_debit_Wh": Q(actual, u), **record})
            episodes.append(records)
        output[tag] = episodes
    return output


def evaluate_arm(source, daily, saved, gate, arm, runs, losses, plan):
    original, opening, summary, grid, ceiling, capacity, data, _ = source
    cap = int(gate) * grid.power_units_per_W
    ar = original.ARMS.index(arm)
    starting = {r["date"]: r["basis_points"] for r in daily["by_gate"][gate][arm]["rows"]}
    need(list(starting) == list(data), "same service and calendar")
    demand = {d: summary.summaries(*data[d], grid, ceiling)[ar] for d in data}
    day_energy = {d: sum(k for k, _ in tape) * grid.bins * grid.efficiency_den for d, tape in demand.items()}
    unit = grid.energy_units_per_Wh

    @cache
    def evaluate(r):
        result = {}
        for d, tape in demand.items():
            level = max(0, starting[d] - r)
            envelope = opening.evaluate(tape, level, cap, grid)
            band, blocked = opening.limits(envelope, cap, capacity)
            need(not blocked and envelope.replenishment >= 0, "inherited daily robust stock conditions")
            result[d] = (Stock(*band, envelope.replenishment), level, day_energy[d] * level)
        return result

    @cache
    def stock(k):
        return {day: values[0] for day, values in evaluate(k).items()}

    baseline = sum(x[2] for x in evaluate(0).values())
    arms = {}
    for design in ("chronological", "any_order"):
        previously = saved["by_gate"][gate][arm][design]
        r0 = previously["minimum_reduction_basis_points"]
        need(all(list(stock(r0)[d]) == old["stock_units"] for d, old in previously["days"].items()),
             "same zero-debit stock bounds")
        old_bound = project_frontier(stock(r0), runs, design, grid)
        original_bound = project_frontier(stock(0), runs, design, grid)
        need(old_bound["max_debit_units"] is not None and
             (original_bound["max_debit_units"] is not None) == previously["original_target_certificate"]["feasible"],
             "prior carry feasibility matches the analytic debit frontier")
        sequence = runs if design == "chronological" else [list(reversed(data))]
        anchors = {}
        for tag, amount in zip(plan["debit_Wh"], losses, strict=True):
            def decide(r):
                return finite(stock(r), runs, amount) if design == "chronological" else repeatable(stock(r), amount)

            cap_reduction = max(starting.values())
            if not decide(cap_reduction)[0]["feasible"]:
                anchors[tag] = {"debit_units": amount, "feasible": False,
                                "zero_service_certificate": decide(cap_reduction)[0]}
                continue
            reduction = least_reduction(cap_reduction, lambda r: decide(r)[0]["feasible"])
            best, required = decide(reduction)
            need(reduction >= r0 and (amount != 0 or reduction == r0), "no-loss and monotonic reduction parity")
            previous = decide(reduction - 1)[0] if reduction else None
            need(best["feasible"] and (previous is None or not previous["feasible"]), "one less reduction is infeasible")
            compiled = evaluate(reduction)
            delivery = sum(x[2] for x in compiled.values())
            anchors[tag] = {"feasible": True, "debit_units": amount, "minimum_reduction_basis_points": reduction,
                "additional_reduction_vs_zero_debit_basis_points": reduction - r0,
                "original_delivery_Wh": Q(baseline, unit), "retained_delivery_Wh": Q(delivery, unit),
                "reduction_in_delivery_Wh": Q(baseline - delivery, unit),
                "certificate": best, "preceding_reduction_certificate": previous, "reserve_by_date_units": required,
                "replay": ledgers(sequence, compiled, required, source, arm, cap, amount, tag == "1") if amount else None}
        arms[design] = {"zero_debit_optimum_basis_points": r0, "original_target_debit_frontier": original_bound,
                        "zero_debit_optimum_frontier": old_bound, "by_debit_Wh": anchors}
    return arms


def analyze(plan, bound, pin):
    source, daily, parent = bound
    runs = parent["runs"]
    grid = source[3]
    amounts = [Q(t) * grid.energy_units_per_Wh for t in plan["debit_Wh"]]
    need(all(x.denominator == 1 and 0 <= x <= source[5] for x in amounts), "on-grid nonnegative debit")
    debit = [x.numerator for x in amounts]
    result = {gate: {arm: evaluate_arm(source, daily, parent, gate, arm, runs, debit, plan)
                     for arm in source[0].ARMS} for gate in parent["by_gate"]}
    return {"version": plan["version"], "freeze_sha256": pin, "runs": runs,
            "excluded": parent["excluded"], "by_gate": result}


def manifest(plan):
    return {"version": plan["version"], "before_first_midnight_debit_scores": True,
            "files_sha256": {f: digest(HERE / f) for f in FILES}}


def frozen(plan, pin):
    p = HERE / "freeze.json"
    need(pin == digest(p) and read(p) == manifest(plan), "external pin and unchanged midnight debit method")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=("freeze", "capture", "replay"))
    p.add_argument("--freeze-sha256")
    args = p.parse_args()
    plan = read(HERE / "protocol.json")
    source = bind(plan)

    def store(path, value):
        body = encode(value)
        if args.action == "replay":
            need(path.read_bytes() == body, f"exact replay {path.name}")
        else:
            with path.open("xb") as file:
                file.write(body)

    if args.action == "freeze":
        store(HERE / "freeze.json", manifest(plan))
        print(digest(HERE / "freeze.json"))
        return
    pin = args.freeze_sha256
    frozen(plan, pin)
    folder = HERE / "results"
    if args.action == "capture":
        folder.mkdir()
    store(folder / "first-attempt.json", {"exclusive": True, "freeze_sha256": pin})
    store(folder / "study.json", analyze(plan, source, pin))
    print(json.dumps({"status": "PASS", "study_sha256": digest(folder / "study.json")}))


if __name__ == "__main__":
    main()
