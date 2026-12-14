"""Freeze and replay before-day PV commitments and physically carried stock."""

import argparse
from datetime import date, timedelta
from fractions import Fraction as Q
from functools import cache
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import sys

from commitment import commitment, dispatch, greatest, opening_limits, supports


HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("pv-cyclic-resolution-v1")
RECEIPT = OWNER / "docs/results/2026/11-25/pv-cyclic-resolution-verification.json"
FILES = ("README.md", "protocol.json", "commitment.py", "run.py", "audit.py", "tests/test_commitment.py")
ARMS = ("fixed_june", "trailing_complete_days")


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def load(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def parent_module(file, name):
    spec = importlib.util.spec_from_file_location(name, PARENT / file)
    parent = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(PARENT))
    try:
        spec.loader.exec_module(parent)
    finally:
        sys.path.pop(0)
    return parent


def bind(plan):
    require(digest(RECEIPT) == plan["parent_receipt_sha256"], "pinned resolution receipt")
    receipt = load(RECEIPT)
    require(receipt["status"] == "PASS" and receipt["input"]["producer_version"] == plan["producer_version"],
            "accepted resolution study and EN-01 projection")
    for name, pin in receipt["artifacts_sha256"].items():
        require(digest(OWNER / name) == pin, f"unchanged parent output {name}")
    for name, pin in load(PARENT / "freeze.json")["files_sha256"].items():
        require(digest(PARENT / name) == pin, f"unchanged sealed implementation {name}")
    parent = parent_module("run.py", "pv_cyclic_input")
    inherited = load(PARENT / "protocol.json")
    projection = parent.bind(inherited)
    return parent, {**inherited, "first_day": plan["calibration_from"]}, projection, load(PARENT / "results/study.json")


def assemble(parent, input_plan, projection, day_gate, grid):
    dates, tape = parent.read_days(projection, input_plan)
    admitted, excluded = {}, []
    for prev, day in zip(dates, dates[1:]):
        values, history = tape[day], tape[prev][-grid.bins:]
        gaps, pre_gaps = values.count(None), history.count(None)
        if gaps or pre_gaps:
            excluded.append({"date": day, "missing_day_bins": gaps, "missing_midnight_history_bins": pre_gaps})
        else:
            admitted[day] = parent.tape(values, history, grid)[0]
    june = [d for d in admitted if d < day_gate]
    targets = [d for d in admitted if d >= day_gate]
    return admitted, excluded, june, targets


def score(plan, admitted, training, targets, previous, limit, grid, capacity):
    power = limit * grid.power_units_per_W
    max_fraction = grid.fraction_steps
    unit = grid.energy_units_per_Wh
    stride = plan["commitment_stride_basis_points"]
    proportion = Q(plan["historical_support_fraction"])
    gain, use = grid.efficiency_num, grid.efficiency_den

    @cache
    def interval(day, fraction):
        return opening_limits(admitted[day], fraction, power, capacity, gain, use)

    state = dict.fromkeys(ARMS, 0)
    past = list(training)
    prior_day = None
    rows = []
    for day in targets:
        adjacent = prior_day is not None and date.fromisoformat(day) - date.fromisoformat(prior_day) == timedelta(days=1)
        histories = {"fixed_june": training, "trailing_complete_days": past[-plan["recent_complete_days"]:]}
        results = {}
        free = previous[day]["ten_second"]["maximum_basis_points"]
        require(interval(day, free) is not None and (free == max_fraction or interval(day, free + 1) is None),
                "same retrospective free-opening maximum")
        for arm, history in histories.items():
            require(history and all(old < day for old in history), "only completed history before issue")
            stock = state[arm] if adjacent else 0
            needed = -(-len(history) * proportion.numerator // proportion.denominator)
            chosen, supported, next_supported = commitment(history, stock, max_fraction, stride, needed, interval)
            require(supported >= needed and (next_supported is None or next_supported < needed), "maximal supported commitment")
            same = greatest(lambda level: supports(interval(day, level), stock), max_fraction)
            metrics = dispatch(admitted[day], chosen, stock, power, capacity, gain, use)
            passes = metrics["unmet"] == 0 and metrics["closing"] >= stock
            require(0 <= same <= free and (chosen <= same) == passes, "same-opening frontier and complete physical replay agree")
            results[arm] = {"training_dates": history, "required_historical_support": needed,
                "supported_days": supported, "next_supported_days": next_supported, "committed_basis_points": chosen,
                "same_opening_oracle_basis_points": same, "opening_Wh": Q(stock, unit),
                "inventory_at_gap_Wh": Q(0 if adjacent else state[arm], unit),
                "energy_Wh": {**{k: Q(v, unit) for k, v in metrics.items() if k != "curtailed_numerator"},
                              "curtailed_AC": Q(metrics["curtailed_numerator"] * use, gain * unit)},
                "served_and_replenished": passes,
                "full_service_and_exact_closure": metrics["unmet"] == 0 and metrics["closing"] == stock}
            state[arm] = metrics["closing"]
        rows.append({"date": day, "continuous_from_previous_day": adjacent, "free_opening_oracle_basis_points": free,
                     "arms": results})
        past.append(day)
        prior_day = day
    return rows


def summarize(rows, arm):
    records = [r["arms"][arm] for r in rows]
    totals = {k: sum(r["energy_Wh"][k] for r in records) for k in ("requested", "direct", "stock_service", "unmet")}
    return {"days": len(records), "served_and_replenished": sum(r["served_and_replenished"] for r in records),
            "full_service_and_exact_closure": sum(r["full_service_and_exact_closure"] for r in records),
            "full_service": sum(r["energy_Wh"]["unmet"] == 0 for r in records),
            "not_replenished": sum(r["energy_Wh"]["closing"] < r["opening_Wh"] for r in records),
            "terminal_stock_shortfall_Wh": sum(max(0, r["opening_Wh"] - r["energy_Wh"]["closing"]) for r in records),
            "mean_commitment_basis_points": Q(sum(r["committed_basis_points"] for r in records), len(records)),
            "mean_oracle_penalty_from_opening_basis_points": Q(sum(
                row["free_opening_oracle_basis_points"] - score["same_opening_oracle_basis_points"]
                for row, score in zip(rows, records, strict=True)), len(records)),
            "scheduled_Wh": totals["requested"], "delivered_Wh": totals["direct"] + totals["stock_service"],
            "unmet_Wh": totals["unmet"], "inventory_at_gap_Wh": sum(r["inventory_at_gap_Wh"] for r in records)}


def study(plan, pin, parent, inherited, projection, previous):
    eta = Q(inherited["round_trip_efficiency"])
    native, period = inherited["native_seconds"], inherited["target_seconds"]
    grid = parent.Grid(inherited["fraction_scale"], period // native, native, eta.numerator, eta.denominator)
    capacity = Q(inherited["usable_stock_Wh"]) * grid.energy_units_per_Wh
    require(capacity.denominator == 1, "exact stock scaling")
    admitted, excluded, june, targets = assemble(parent, inherited, projection, plan["evaluation_from"], grid)
    require(len(june) >= plan["recent_complete_days"] and len(targets) == 56, "same held-out cohort and sufficient June histories")
    require([r for r in excluded if r["date"] >= plan["evaluation_from"]] == previous["excluded"], "same excluded holdout dates")
    output = {}
    for limit in inherited["directional_cap_W"]:
        reference = {r["date"]: r for r in previous["by_power_W"][str(limit)]["rows"]}
        require(set(reference) == set(targets), "same paired dates across power limits")
        rows = score(plan, admitted, june, targets, reference, limit, grid, capacity.numerator)
        output[str(limit)] = {"rows": rows, "summary": {arm: summarize(rows, arm) for arm in ARMS}}
    base, rolling = (output["2100"]["summary"][arm] for arm in ARMS)
    return {"status": "PASS", "version": plan["version"], "freeze_sha256": pin, "june_dates": june,
            "excluded": excluded, "by_power_W": output,
            "primary_criterion_met": rolling["delivered_Wh"] > base["delivered_Wh"] and
            rolling["served_and_replenished"] >= base["served_and_replenished"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("freeze", "capture", "replay"))
    parser.add_argument("--freeze-sha256")
    args = parser.parse_args()
    plan = load(HERE / "protocol.json")
    reference = bind(plan)
    freeze = HERE / "freeze.json"
    payload = {"version": plan["version"], "frozen_before_first_commitment_scores": True,
                "files_sha256": {p: digest(HERE / p) for p in FILES}}

    def encode(data):
        return (json.dumps(data, sort_keys=True, separators=(",", ":"), default=str) + "\n").encode()

    if args.action == "freeze":
        with freeze.open("xb") as stream:
            stream.write(encode(payload))
        print(digest(freeze))
        return
    pin = args.freeze_sha256
    require(pin == digest(freeze) and load(freeze) == payload, "external pin and unchanged study")
    output = HERE / "results"
    if args.action == "capture":
        output.mkdir()

    def keep(name, data):
        path, body = output / name, encode(data)
        if args.action == "capture":
            with path.open("xb") as stream:
                stream.write(body)
        else:
            require(path.read_bytes() == body, f"byte-identical {name}")

    keep("first-attempt.json", {"exclusive": True, "freeze_sha256": pin})
    result = study(plan, pin, *reference)
    keep("study.json", result)
    print(json.dumps({"status": "PASS", "june_dates": len(result["june_dates"]),
                      "primary_criterion_met": result["primary_criterion_met"], "study_sha256": digest(output / "study.json")}))


if __name__ == "__main__":
    main()
