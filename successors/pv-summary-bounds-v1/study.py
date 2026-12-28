"""Freeze and replay sharp service bounds with compressed PV measurements."""

import argparse
from collections import Counter
from fractions import Fraction as Q
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import sys

from robust import extreme_counts, gates, optimize

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("pv-cyclic-resolution-v1")
RECEIPT = OWNER / "docs/results/2026/11-25/pv-cyclic-resolution-verification.json"
FROZEN = ("README.md", "protocol.json", "study.py", "robust.py", "audit.py", "tests/test_robust.py")


def require(condition, label):
    if not condition:
        raise ValueError(label)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def load(path):
    return json.loads(path.read_bytes())


def bind(plan):
    require(digest(RECEIPT) == plan["cyclic_receipt_sha256"], "pinned cyclic receipt")
    receipt = load(RECEIPT)
    for field in ("producer_version", "dataset_doi", "projection_sha256"):
        require(plan[field] == receipt["input"][field], f"matching exchange {field}")
    for path, pin in receipt["artifacts_sha256"].items():
        require(digest(OWNER / path) == pin, f"unchanged parent outcome {path}")
    freeze = load(PARENT / "freeze.json")
    for path, pin in freeze["files_sha256"].items():
        require(digest(PARENT / path) == pin, f"unchanged parent code {path}")
    sys.path.insert(0, str(PARENT))
    try:
        from run import bind as bind_producer, read_days
        from cyclic import Grid
    finally:
        sys.path.pop(0)
    spec = load(PARENT / "protocol.json")
    efficiency = Q(spec["round_trip_efficiency"])
    grid = Grid(spec["fraction_scale"], spec["target_seconds"] // spec["native_seconds"],
                spec["native_seconds"], efficiency.numerator, efficiency.denominator)
    return spec, grid, bind_producer(spec), read_days, load(PARENT / "results/study.json")


def summaries(values, history, grid, ceiling):
    mean_only, with_extrema = [], []
    past = sum(history)
    unit = grid.fraction_steps * grid.bins
    for start in range(0, len(values), grid.bins):
        block = values[start:start + grid.bins]
        total = sum(block)
        low, high = min(block), max(block)
        require(0 <= low <= high <= ceiling, "measured generation belongs to both envelopes")
        for lo, hi, output in ((0, ceiling, mean_only), (low, high, with_extrema)):
            counts = extreme_counts(total, lo, hi, grid.bins)
            output.append((past, tuple((p * unit, n) for p, n in counts)))
        past = total
    return mean_only, with_extrema


def report(arm, power_cap, stock, grid):
    level, feasible, blocked = optimize(arm, power_cap, stock, grid)

    def value(facts):
        if facts is None:
            return None
        return {"minimum_daily_replenishment_Wh": Q(facts.replenishment, grid.energy_units_per_Wh),
                "max_required_stock_Wh": None if facts.stock_required is None else Q(facts.stock_required, grid.energy_units_per_Wh),
                "maximum_peak_discharge_W": Q(facts.discharge, grid.power_units_per_W),
                "blocked_by": gates(facts, power_cap, stock)}

    return {"guaranteed_basis_points": level, "at_floor": value(feasible), "next": value(blocked)}


def aggregate(rows, grid):
    lower = [r["mean_only"]["guaranteed_basis_points"] for r in rows]
    improved = [r["mean_and_extrema"]["guaranteed_basis_points"] for r in rows]
    ceiling = [r["attainable_ceiling_basis_points"] for r in rows]
    measured = [r["measured_trace_basis_points"] for r in rows]
    arms = dict(zip(("mean_only", "mean_and_extrema", "measured", "ceiling"), (lower, improved, measured, ceiling)))
    average = {k: Q(sum(v), len(v)) for k, v in arms.items()}
    return {"average_basis_points": average,
            "median_basis_points": {k: median(v) for k, v in arms.items()},
            "full_days": {k: v.count(grid.fraction_steps) for k, v in arms.items()},
            "days_extrema_strictly_raise_floor": sum(b > a for a, b in zip(lower, improved)),
            "mean_gap_closed_basis_points": average["mean_and_extrema"] - average["mean_only"],
            "next_blockers": {arm: Counter(b for r in rows if r[arm]["next"] for b in r[arm]["next"]["blocked_by"])
                              for arm in ("mean_only", "mean_and_extrema")}}


def analyze(plan, bound, pin):
    spec, grid, projection, read_days, parent = bound
    baseline = {gate: {r["date"]: r for r in card["rows"]} for gate, card in parent["by_power_W"].items()}
    dates, series = read_days(projection, spec)
    limit = plan["generation_ceiling_W"] * 1000
    storage = Q(spec["usable_stock_Wh"]) * grid.energy_units_per_Wh
    require(storage.denominator == 1, "stock lies on the inherited integer grid")
    excluded = []
    results = {gate: [] for gate in baseline}
    for before, day in zip(dates, dates[1:]):
        history, values = series[before][-grid.bins:], series[day]
        missing = values.count(None), history.count(None)
        if any(missing):
            excluded.append({"date": day, "missing_day_bins": missing[0], "missing_midnight_history_bins": missing[1]})
            continue
        mean, extrema = summaries(values, history, grid, limit)
        for gate, by_day in baseline.items():
            cap = int(gate) * grid.power_units_per_W
            a = report(mean, cap, storage.numerator, grid)
            b = report(extrema, cap, storage.numerator, grid)
            measured, ceiling = (by_day[day][arm]["maximum_basis_points"]
                                 for arm in ("ten_second", "energy_preserving_five_minute"))
            require(0 <= a["guaranteed_basis_points"] <= b["guaranteed_basis_points"] <= measured <= ceiling <= grid.fraction_steps,
                    "nested summary sets include the recorded profile and the constant attainable ceiling")
            results[gate].append({"date": day, "mean_only": a, "mean_and_extrema": b,
                                  "measured_trace_basis_points": measured, "attainable_ceiling_basis_points": ceiling})
    require(excluded == parent["excluded"] and all(len(rows) == len(baseline[k]) == 56 for k, rows in results.items()),
            "same 56 complete dates and six exclusions")
    return {"version": plan["version"], "freeze_sha256": pin, "excluded": excluded,
            "by_power_W": {gate: {"rows": rows, "summary": aggregate(rows, grid)} for gate, rows in results.items()}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("freeze", "capture", "replay"))
    parser.add_argument("--freeze-sha256")
    args = parser.parse_args()
    plan = load(HERE / "protocol.json")
    bound = bind(plan)
    freeze = HERE / "freeze.json"
    body = {"version": plan["version"], "before_first_summary_bound_scores": True,
            "files_sha256": {name: digest(HERE / name) for name in FROZEN}}

    def store(path, value):
        raw = (json.dumps(value, default=str, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode()
        if args.operation == "replay":
            require(path.read_bytes() == raw, f"byte-identical replay {path.name}")
        else:
            with path.open("xb") as stream:
                stream.write(raw)

    if args.operation == "freeze":
        store(freeze, body)
        print(digest(freeze))
        return
    pin = args.freeze_sha256
    require(digest(freeze) == pin and load(freeze) == body, "external pin and unchanged summary protocol")
    out = HERE / "results"
    if args.operation == "capture":
        out.mkdir()
    store(out / "first-attempt.json", {"exclusive": True, "freeze_sha256": pin})
    data = analyze(plan, bound, pin)
    store(out / "study.json", data)
    print(json.dumps({"status": "PASS", "days_per_gate": len(data["by_power_W"]["2100"]["rows"]),
                      "study_sha256": digest(out / "study.json")}))


if __name__ == "__main__":
    main()
