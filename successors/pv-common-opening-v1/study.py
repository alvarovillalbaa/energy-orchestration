"""Freeze and replay PV deliveries with a common prescribed opening stock."""

import argparse
from collections import Counter
from fractions import Fraction as Q
from functools import cache
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import sys

from opening import evaluate, limits, maximum, minimum_loss

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("pv-summary-bounds-v1")
RECEIPT = OWNER / "docs/results/2026/11-26/pv-summary-bounds-verification.json"
FROZEN = ("README.md", "protocol.json", "opening.py", "study.py", "audit.py", "tests/test_opening.py")


def require(test, message):
    if not test:
        raise ValueError(message)


def load(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def bind(plan):
    require(digest(RECEIPT) == plan["summary_receipt_sha256"], "pinned summary receipt")
    receipt = load(RECEIPT)
    require(receipt["source"]["dataset_doi"] == plan["dataset_doi"], "same immutable PV projection")
    for name, pin in receipt["files_sha256"].items():
        require(digest(OWNER / name) == pin, f"unchanged parent artifact {name}")
    for name, pin in load(PARENT / "freeze.json")["files_sha256"].items():
        require(digest(PARENT / name) == pin, f"unchanged parent freeze input {name}")
    loader = importlib.util.spec_from_file_location("summary_parent", PARENT / "study.py")
    parent = importlib.util.module_from_spec(loader)
    sys.path.insert(0, str(PARENT))
    try:
        loader.loader.exec_module(parent)
    finally:
        sys.path.pop(0)
    inherited = load(PARENT / "protocol.json")
    return inherited, parent, parent.bind(inherited), load(PARENT / "results/study.json")


def day_solver(blocks, cap, grid):
    @cache
    def facts(level):
        return evaluate(blocks, level, cap, grid)

    return facts


def bounds_report(facts, cap, stock, grid, opening):
    band, flags = limits(facts, cap, stock, opening)
    u = grid.energy_units_per_Wh
    return {"opening_band_Wh": [Q(x, u) for x in band], "blocked_by": flags,
            "minimum_daily_replenishment_Wh": Q(facts.replenishment, u), "worst_drawdown_Wh": Q(facts.drawdown, u),
            "maximum_peak_discharge_W": Q(facts.discharge, grid.power_units_per_W)}


def endpoints(facts, cap, stock, grid, ceiling, opening=None):
    def check(level):
        return limits(facts(level), cap, stock, opening)[1]

    level = maximum(check, ceiling)
    best = bounds_report(facts(level), cap, stock, grid, opening)
    following = None if level == grid.fraction_steps else bounds_report(facts(level + 1), cap, stock, grid, opening)
    require(not best["blocked_by"] and (following is None or following["blocked_by"]), "exact feasible and blocked endpoints")
    return {"basis_points": level, "feasible": best, "next": following}


def cohort(days, cap, stock, grid):
    def intersection(loss):
        intervals = []
        rejected = {}
        for day, ceiling, facts in days:
            (lo, hi), flags = limits(facts(max(0, ceiling - loss)), cap, stock)
            intervals.append((day, lo, hi))
            if flags:
                rejected[day] = flags
        lo = max(v[1] for v in intervals)
        hi = min(v[2] for v in intervals)
        band = {"max_lower_Wh": Q(lo, grid.energy_units_per_Wh), "min_upper_Wh": Q(hi, grid.energy_units_per_Wh),
                "max_lower_dates": [r[0] for r in intervals if r[1] == lo],
                "min_upper_dates": [r[0] for r in intervals if r[2] == hi], "blocked_dates": rejected}
        return (not rejected and lo <= hi), band

    floor = minimum_loss(intersection, grid.fraction_steps)
    yes, accepted = intersection(floor)
    no, rejected = intersection(floor - 1) if floor else (False, None)
    require(yes and not no, "exact minimum shared-opening loss")
    return {"minimum_worst_loss_basis_points": floor, "intersection": accepted, "one_less_loss": rejected}


def summarize(rows, fractions):
    base = [r["adjustable_basis_points"] for r in rows]
    levels = {"common_per_day": [r["common_per_day"]["basis_points"] for r in rows]}
    levels.update({fraction: [r["fixed"][fraction]["basis_points"] for r in rows] for fraction in fractions})
    result = {"parent_mean_basis_points": Q(sum(base), len(base))}
    for label, series in levels.items():
        losses = [a - b for a, b in zip(base, series)]
        caps = [r["common_per_day"] if label == "common_per_day" else r["fixed"][label] for r in rows]
        result[label] = {"mean_basis_points": Q(sum(series), len(series)), "days_below_parent": sum(l > 0 for l in losses),
                         "maximum_loss_basis_points": max(losses),
                         "next_blockers": Counter(reason for row in caps if row["next"] for reason in row["next"]["blocked_by"])}
    return result


def analyze(plan, bound, pin):
    inherited, parent, source, previous = bound
    spec, grid, projection, read_days, _ = source
    dates, data = read_days(projection, spec)
    fractions = {name: Q(name) for name in plan["fixed_opening_capacity_fractions"]}
    stock = Q(spec["usable_stock_Wh"]) * grid.energy_units_per_Wh
    require(stock.denominator == 1 and all(0 <= f <= 1 for f in fractions.values()), "physical stock grid")
    stock = stock.numerator
    excluded, tapes = [], {}
    for prior, date in zip(dates, dates[1:]):
        values, history = data[date], data[prior][-grid.bins:]
        missing = values.count(None), history.count(None)
        if any(missing):
            excluded.append({"date": date, "missing_day_bins": missing[0], "missing_midnight_history_bins": missing[1]})
        else:
            bounds = parent.summaries(values, history, grid, inherited["generation_ceiling_W"] * 1000)
            tapes[date] = dict(zip(("mean_only", "mean_and_extrema"), bounds))
    require(excluded == previous["excluded"] and len(tapes) == 56, "same complete dates and exclusions")
    output = {}
    for gate, card in previous["by_power_W"].items():
        cap = int(gate) * grid.power_units_per_W
        require([r["date"] for r in card["rows"]] == list(tapes), "same matched cohort")
        group = {}
        for arm in ("mean_only", "mean_and_extrema"):
            days, rows = [], []
            for r in card["rows"]:
                date, base = r["date"], r[arm]["guaranteed_basis_points"]
                facts = day_solver(tapes[date][arm], cap, grid)
                days.append((date, base, facts))
                common = endpoints(facts, cap, stock, grid, base)
                fixed = {f: endpoints(facts, cap, stock, grid, common["basis_points"], opening * stock)
                         for f, opening in fractions.items()}
                rows.append({"date": date, "adjustable_basis_points": base,
                             "common_per_day": common, "fixed": fixed})
            group[arm] = {"summary": summarize(rows, fractions), "cohort": cohort(days, cap, stock, grid), "rows": rows}
        output[gate] = group
    return {"version": plan["version"], "freeze_sha256": pin, "excluded": excluded, "by_power_W": output}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=("freeze", "capture", "replay"))
    parser.add_argument("--freeze-sha256")
    args = parser.parse_args()
    plan = load(HERE / "protocol.json")
    inputs = bind(plan)
    freeze = HERE / "freeze.json"
    body = {"version": plan["version"], "frozen_before_first_common_opening_scores": True,
            "files_sha256": {name: digest(HERE / name) for name in FROZEN}}

    def store(path, record):
        data = (json.dumps(record, default=str, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode()
        if args.operation == "replay":
            require(data == path.read_bytes(), f"byte-identical replay {path.name}")
        else:
            with path.open("xb") as stream:
                stream.write(data)

    if args.operation == "freeze":
        store(freeze, body)
        print(digest(freeze))
        return
    pin = args.freeze_sha256
    require(digest(freeze) == pin and load(freeze) == body, "external pin and unchanged common opening protocol")
    out = HERE / "results"
    if args.operation == "capture":
        out.mkdir()
    store(out / "first-attempt.json", {"exclusive": True, "freeze_sha256": pin})
    value = analyze(plan, inputs, pin)
    store(out / "study.json", value)
    print(json.dumps({"status": "PASS", "study_sha256": digest(out / "study.json"),
                      "days": len(value["by_power_W"]["2100"]["mean_only"]["rows"])}))


if __name__ == "__main__":
    main()
