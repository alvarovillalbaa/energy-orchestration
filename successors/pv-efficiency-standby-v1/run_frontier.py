"""Seal, capture and replay the continuous efficiency–standby frontier."""

import argparse
from fractions import Fraction as Q
from functools import cache
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys

from frontier import separate, slices, solve_polygon


HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("pv-standby-capacity-v1")
RECEIPT = OWNER / "docs/results/2026/11-27/pv-standby-capacity-verification.json"
METHOD = ("README.md", "protocol.json", "frontier.py", "run_frontier.py",
          "audit_frontier.py", "tests/test_frontier.py")


def parent_runner():
    spec = spec_from_file_location("pv_capacity_producer", PARENT / "run.py")
    module = module_from_spec(spec)
    sys.path.insert(0, str(PARENT))
    try:
        spec.loader.exec_module(module)
    finally:
        sys.path.pop(0)
    return module


prior = parent_runner()
claim, digest, encode, need, read = (getattr(prior, name) for name in ("claim", "digest", "encode", "need", "read"))


def bind(plan, independent=False):
    need(digest(RECEIPT) == plan["standby_capacity_receipt_sha256"], "pinned capacity producer")
    evidence = read(RECEIPT)
    need(evidence["status"] == "PASS", "verified capacity producer")
    for name, pin in evidence["files_sha256"].items():
        need(digest(OWNER / name) == pin, f"unchanged capacity artifact {name}")
    original = read(PARENT / "protocol.json")
    prior.verify(original, evidence["freeze_sha256"])
    source, daily, standby, producer, audit = prior.admitted(original, independent=independent)
    need(evidence["source"]["dataset"] == plan["dataset"], "same TalTech archive")
    record = read(PARENT / "results/study.json")
    need(record["runs"] == standby["runs"] and record["excluded"] == standby["excluded"], "same study cohort")
    return original, source, daily, record, audit


def manifest(plan):
    return {"study": plan["study"], "before_first_continuous_frontier": True,
            "standby_capacity_receipt_sha256": plan["standby_capacity_receipt_sha256"],
            "files_sha256": {n: digest(HERE / n) for n in METHOD}}


def check_freeze(plan, pin):
    p = HERE / "freeze.json"
    need(digest(p) == pin and read(p) == manifest(plan), "external pin and exact method")


def identity(source, record, plan):
    grid, old, data = source[3], source[5], source[6]
    days = list(data)
    need([d for run in record["runs"] for d in run] == days, "ordered exact calendar partition")
    n, rem = divmod(86400, grid.seconds * grid.bins)
    need(rem == 0 and all(len(values) == n * grid.bins for values, _ in data.values()), "full admissible days")
    power = grid.power_units_per_W
    capacity = Q(plan["deliverable_capacity_Wh"]) * power * (3600 // grid.seconds)
    need(capacity.denominator == 1 and capacity*grid.efficiency_den == old, "original deliverable stock")
    runs = [(days.index(run[0])*n, (days.index(run[-1])+1)*n) for run in record["runs"]]
    spans = [(index*n, (index+1)*n) for index in range(len(days))]
    return days, runs, spans, power, int(capacity)


def calculate(gate, arm, source, daily, notes, scope, plan):
    original, _, summary, grid, ceiling, _, raw, _ = source
    _, runs, spans, power, capacity = scope
    cap = int(gate) * power
    levels = {r["date"]: r["basis_points"] for r in daily["by_gate"][gate][arm]["rows"]}
    need(list(levels) == list(raw), "same original daily service")
    mode = original.ARMS.index(arm)
    blocks = []
    for date, profile in raw.items():
        for demand, extremes in summary.summaries(*profile, grid, ceiling)[mode]:
            target = demand * levels[date]
            blocks.append(tuple((min(cap, max(0, p-target)), max(0, target-p), count) for p, count in extremes))
    eta = list(map(Q, plan["conversion_efficiency_interval"]))
    standby = list(map(Q, plan["standby_interval_W"]))
    es = list(map(Q, plan["efficiency_slices"]))
    ss = list(map(Q, plan["standby_slices_W"]))
    blocked = [date for date, (a, b) in zip(raw, spans, strict=True)
               if any(d > cap for group in blocks[a:b] for _, d, _ in group)]

    record = {}
    for regime in ("chronological", "any_order"):
        @cache
        def locate(pt):
            return separate(blocks, runs, spans, pt, power, capacity, regime == "any_order")

        answer = {"vertices": [], "cuts": []} if blocked else solve_polygon(eta, standby, locate)
        values = ({k: {str(x): None for x in grid_values}
                   for k, grid_values in (("max_standby_W", es), ("min_efficiency", ss))}
                  if blocked else slices(eta, standby, answer["cuts"], es, ss))
        answer.update(values)
        for rate, s in [(0, Q(0)), (1000, Q(1)), (5000, Q(5))]:
            ancestor = next(r for r in notes["cases"] if r["gate_W"] == gate and r["summary"] == arm and
                            r["standby_mW"] == rate and r["placement"] == "distributed")
            old = ancestor["anchors_by_reduction_bp"]["0"]
            body = old["chronological"] if regime == "chronological" else (
                old["arbitrary"]["indefinite"] if old["arbitrary"] else None)
            expected = bool(body and body["minimum_capacity_units"] is not None and
                            body["minimum_capacity_units"] <= notes["inherited_capacity_units"])
            boundary = values["min_efficiency"][str(s)]
            seen = boundary is not None and boundary <= Q("0.81")
            need(seen == expected, "exact 81 percent parent control")
        record[regime] = answer
    return {"power_infeasible_dates": blocked, **record}


def solve(plan, binding, pin):
    parent, source, daily, notes, _ = binding
    scope = identity(source, notes, plan)
    dates, _, _, power, capacity = scope
    return {"study": plan["study"], "freeze_sha256": pin, "dates": dates, "runs": notes["runs"],
            "excluded": notes["excluded"], "slots_per_summary": source[3].bins, "step_s": source[3].seconds,
            "power_units_per_W": power, "capacity_power_slot_units": capacity,
            "frontiers": {g: {a: calculate(g, a, source, daily, notes, scope, plan) for a in parent["summaries"]}
                          for g in parent["gates_W"]}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("seal", "capture", "replay"))
    parser.add_argument("--freeze-sha256")
    args = parser.parse_args()
    plan = read(HERE / "protocol.json")
    binding = bind(plan)
    folder = HERE / "results"
    if args.action == "seal":
        need(not folder.exists(), "unattempted version")
        claim(HERE / "freeze.json", manifest(plan))
        print(digest(HERE / "freeze.json"))
        return
    pin = args.freeze_sha256
    check_freeze(plan, pin)
    first = {"study": plan["study"], "freeze_sha256": pin, "exclusive": True}
    marker, study = folder / "first-attempt.json", folder / "study.json"
    if args.action == "capture":
        folder.mkdir()
        claim(marker, first)
        claim(study, solve(plan, binding, pin))
    else:
        need(marker.read_bytes() == encode(first), "same first attempt")
        need(study.read_bytes() == encode(solve(plan, binding, pin)), "exact primary replay")
    print(digest(study))


if __name__ == "__main__":
    main()
