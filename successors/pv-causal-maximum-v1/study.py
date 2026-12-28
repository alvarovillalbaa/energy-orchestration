"""Find and freeze the maximum causal service on the inherited lattice."""

import argparse
from fractions import Fraction as Q
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("pv-causal-restoration-v1.0.1")
RECEIPT = OWNER / "docs/results/2026/11-26/pv-causal-restoration-verification.json"
FILES = ("README.md", "protocol.json", "study.py", "interval.py", "audit.py", "tests/test_intervals.py")

sys.path.insert(0, str(PARENT))
from run_corrected import FIRST, bind, digest, encode, need, read
sys.path.pop(0)

sys.path.insert(0, str(FIRST))
from viability import certificate, extreme, replay
sys.path.pop(0)

from interval import rejected_floor, slack_segments


def inputs(plan):
    need(digest(RECEIPT) == plan["parent_receipt_sha256"], "pinned corrected causal receipt")
    receipt = read(RECEIPT)
    need(receipt["status"] == "PASS" and receipt["source"]["dataset_doi"] == plan["dataset_doi"],
         "verified parent and named data source")
    for file, pin in receipt["files_sha256"].items():
        need(digest(OWNER / file) == pin, f"unchanged parent artifact {file}")
    for file, pin in read(PARENT / "freeze.json")["files_sha256"].items():
        need(digest(PARENT / file) == pin, f"unchanged parent method {file}")
    original, (opening, (bounds, summary, origin, _), upper) = bind(read(PARENT / "protocol.json"))
    spec, grid, projection, read_days, _ = origin
    dates, data = read_days(projection, spec)
    capacity = Q(spec["usable_stock_Wh"]) * grid.energy_units_per_Wh
    need(capacity.denominator == 1, "declared exact capacity")
    known, excluded = {}, []
    for yesterday, date in zip(dates, dates[1:]):
        powers, history = data[date], data[yesterday][-grid.bins:]
        missing_day, missing_history = powers.count(None), history.count(None)
        if missing_day or missing_history:
            excluded.append({"date": date, "missing_day_bins": missing_day,
                             "missing_midnight_history_bins": missing_history})
        else:
            known[date] = (powers, history)
    need(excluded == upper["excluded"] and len(known) == receipt["source"]["complete_days"],
         "fixed day roster and exclusions")
    need(set(map(str, plan["power_gates_W"])) == upper["by_power_W"].keys() and
         tuple(plan["summary_arms"]) == original.ARMS, "fixed converter gates and summary arms")
    need(grid.power_units_per_W % 1000 == 0, "milliwatt source grid")
    return original, opening, summary, grid, bounds["generation_ceiling_W"] * 1000, capacity.numerator, known, upper


def concentrated(blocks, reverse):
    for block in blocks:
        for power, count in sorted(extreme(block.total, block.low, block.high, block.count), reverse=reverse):
            for _ in range(count):
                yield power


def maximize(blocks, ancestor, powers, maximum, opening, cap, capacity, grid):
    level, rejected = maximum, []
    while True:
        tape = [b._replace(target=b.target * level) for b in blocks]
        old_band, blockers = opening.limits(opening.evaluate(ancestor, level, cap, grid), cap, capacity)
        need(not blockers, "trial lies inside the inherited noncausal domain")
        tails, band, flags, weakest, _ = certificate(tape, cap, capacity, old_band, grid)
        if not flags:
            break
        need(level > 0, "zero service is feasible")
        slack, state, _ = weakest
        if slack < 0:
            state = state[:3]
            lower = rejected_floor(slack_segments(blocks, state, cap, grid, level), level, slack)
            rejected.append({"first": lower, "last": level, "continuation": state, "slack_at_last_units": slack})
        else:
            lower = level
            rejected.append({"first": level, "last": level, "empty_band_units": band})
        level = lower - 1

    unit = grid.fraction_steps * grid.bins
    sequences = {"measured": (p * unit for p in powers), "early_low": concentrated(tape, False),
                 "early_high": concentrated(tape, True)}
    return {"max_basis_points": level, "noncausal_basis_points": maximum,
            "inherited_opening_band_units": old_band, "causal_opening_band_units": band,
            "opening_band_Wh": [Q(edge, grid.energy_units_per_Wh) for edge in band],
            "rejections": rejected,
            "witnesses": {name: replay(tape, sequence, tails, band[0], capacity, cap, grid)
                          for name, sequence in sequences.items()}}


def summarize(rows):
    maxima = [r["max_basis_points"] for r in rows]
    parents = [r["noncausal_basis_points"] for r in rows]
    losses = [p - m for p, m in zip(parents, maxima, strict=True)]
    return {"positive_maximum_days": sum(m > 0 for m in maxima), "retained_parent_days": losses.count(0),
            "minimum_maximum_basis_points": min(maxima), "largest_maximum_basis_points": max(maxima),
            "mean_maximum_basis_points": Q(sum(maxima), len(maxima)),
            "mean_parent_basis_points": Q(sum(parents), len(parents)), "worst_loss_basis_points": max(losses),
            "rejection_intervals": sum(len(r["rejections"]) for r in rows), "covered_infeasible_levels": sum(losses)}


def analyze(plan, pin, bound):
    original, opening, summary, grid, ceiling, capacity, known, upper = bound
    results = {}
    for gate in plan["power_gates_W"]:
        cap = gate * grid.power_units_per_W
        arms = results[str(gate)] = {}
        for index, arm in enumerate(plan["summary_arms"]):
            rows = []
            archived = upper["by_power_W"][str(gate)][arm]["rows"]
            need([r["date"] for r in archived] == list(known), "same chronological day roster")
            for parent in archived:
                date = parent["date"]
                powers, history = known[date]
                blocks = original.day_blocks(powers, history, grid, ceiling, arm, 1)
                ancestor = summary.summaries(powers, history, grid, ceiling)[index]
                upper_limit = parent["common_per_day"]["basis_points"]
                row = maximize(blocks, ancestor, powers, upper_limit, opening, cap, capacity, grid)
                rows.append({"date": date, **row})
            arms[arm] = {"summary": summarize(rows), "rows": rows}
    return {"version": plan["version"], "freeze_sha256": pin, "excluded": upper["excluded"], "by_gate": results}


def manifest(plan):
    return {"version": plan["version"], "before_first_maximum_search": True,
            "files_sha256": {name: digest(HERE / name) for name in FILES}}


def frozen(plan, pin):
    freeze = HERE / "freeze.json"
    need(pin == digest(freeze) and read(freeze) == manifest(plan), "external pin and unchanged maximum method")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("freeze", "capture", "replay"))
    parser.add_argument("--freeze-sha256")
    args = parser.parse_args()
    plan = read(HERE / "protocol.json")

    def save(path, record):
        value = encode(record)
        if args.action == "replay":
            need(path.read_bytes() == value, f"exact replay {path.name}")
        else:
            with path.open("xb") as handle:
                handle.write(value)

    if args.action == "freeze":
        inputs(plan)
        save(HERE / "freeze.json", manifest(plan))
        print(digest(HERE / "freeze.json"))
        return
    pin = args.freeze_sha256
    frozen(plan, pin)
    bound = inputs(plan)
    output = HERE / "results"
    if args.action == "capture":
        output.mkdir()
    save(output / "first-attempt.json", {"exclusive": True, "freeze_sha256": pin})
    save(output / "study.json", analyze(plan, pin, bound))
    print(json.dumps({"status": "PASS", "study_sha256": digest(output / "study.json")}))


if __name__ == "__main__":
    main()
