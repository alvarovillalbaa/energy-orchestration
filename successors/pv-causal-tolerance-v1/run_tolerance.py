"""Freeze and replay the minimum terminal tolerance for inherited PV service."""

import argparse
from fractions import Fraction as Q
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("pv-causal-maximum-v1")
RECEIPT = OWNER / "docs/results/2026/11-26/pv-causal-maximum-verification.json"
FILES = ("README.md", "protocol.json", "terminal.py", "run_tolerance.py", "audit_tolerance.py", "tests/test_terminal.py")

sys.path.insert(0, str(PARENT))
import study as parent
from study import digest, encode, need, read
sys.path.pop(0)

from terminal import Support, combine, frontier, modes, replay
from viability import certificate


def bind(plan):
    need(digest(RECEIPT) == plan["parent_receipt_sha256"], "pinned causal maximum receipt")
    receipt = read(RECEIPT)
    need(receipt["status"] == "PASS" and receipt["source"]["dataset_doi"] == plan["dataset_doi"], "same TalTech projection")
    for f, pin in receipt["files_sha256"].items():
        need(digest(OWNER / f) == pin, f"unchanged causal maximum result {f}")
    design = read(PARENT / "protocol.json")
    pin = receipt["files_sha256"][f"successors/{PARENT.name}/freeze.json"]
    parent.frozen(design, pin)
    return parent.inputs(design), read(PARENT / "results/study.json")


def card(support, capacity, grid):
    u = grid.energy_units_per_Wh
    a, ab = frontier(support, capacity)
    named = modes(support, capacity)
    for mode in named.values():
        if mode is not None:
            mode["allowance_Wh"] = [Q(x, u) for x in mode["allowance_units"]]
            mode["opening_band_Wh"] = [Q(x, u) for x in mode["opening_band_units"]]
    return {"support_units": support, "minimum_shortfall_units": a, "joint_allowance_floor_units": ab,
            "modes": named}


def traces(blocks, powers, unit, stress):
    yield "measured", (x * unit for x in powers)
    if stress:
        yield "early_low", parent.concentrated(blocks, False)
        yield "early_high", parent.concentrated(blocks, True)


def ledger(modes_by_name, tape, cap, capacity, grid, stress=False):
    blocks, tails, powers = tape
    unit = grid.fraction_steps * grid.bins
    return {name: {label: replay(blocks, values, tails, mode["opening_band_units"][0], mode["allowance_units"],
                                capacity, cap, grid)
                   for label, values in traces(blocks, powers, unit, stress and name == "symmetric")}
            for name, mode in modes_by_name.items() if mode is not None}


def aggregate(rows, grid):
    unit = grid.energy_units_per_Wh
    symmetric = [r["modes"]["symmetric"]["allowance_units"][0] for r in rows]
    shortage = [r["modes"]["shortfall_only"]["allowance_units"][0] for r in rows]
    excess = [r["modes"]["surplus_only"]["allowance_units"][1] for r in rows if r["modes"]["surplus_only"] is not None]
    return {"zero_symmetric_days": symmetric.count(0), "symmetric_mean_Wh": Q(sum(symmetric), len(rows) * unit),
            "symmetric_worst_Wh": Q(max(symmetric), unit), "shortfall_only_worst_Wh": Q(max(shortage), unit),
            "surplus_only_available_days": len(excess),
            "surplus_only_available_worst_Wh": Q(max(excess), unit) if excess else None}


def analyze(plan, source, pin):
    bound, previous = source
    original, opening, summary, grid, ceiling, capacity, known, upper = bound
    outcomes = {}
    for gate, arms in upper["by_power_W"].items():
        cap = int(gate) * grid.power_units_per_W
        group = outcomes[gate] = {}
        for index, arm in enumerate(original.ARMS):
            rows, supports, tapes = [], [], {}
            history = previous["by_gate"][gate][arm]["rows"]
            for before, prior in zip(arms[arm]["rows"], history, strict=True):
                date = before["date"]
                level = before["common_per_day"]["basis_points"]
                need(date == prior["date"] and level == prior["noncausal_basis_points"], "same frozen service level")
                powers, midnight = known[date]
                blocks = original.day_blocks(powers, midnight, grid, ceiling, arm, level)
                source_arm = summary.summaries(powers, midnight, grid, ceiling)[index]
                facts = opening.evaluate(source_arm, level, cap, grid)
                inherited, flags = opening.limits(facts, cap, capacity)
                need(not flags and facts.replenishment >= 0, "known admissible noncausal service")
                tails, _, _, slack, edge = certificate(blocks, cap, capacity, inherited, grid)
                support = Support(*inherited, edge[0], max(0, -slack[0]))
                need(0 <= support.initial_floor <= support.terminal_ceiling <= capacity and
                     0 <= support.terminal_floor <= capacity and 0 <= support.terminal_width <= capacity,
                     "same capacity, prefix and suffix guard")
                record = card(support, capacity, grid)
                need((record["modes"]["symmetric"]["allowance_units"][0] == 0) == (prior["max_basis_points"] == level),
                     "zero tolerance agrees with the exact restoration result")
                tapes[date] = (blocks, tails, powers)
                supports.append(support)
                rows.append({"date": date, "basis_points": level, **record,
                             "ledgers": ledger(record["modes"], tapes[date], cap, capacity, grid, stress=True)})
            common = card(combine(supports), capacity, grid)
            common["measured_by_date"] = {date: ledger(common["modes"], tape, cap, capacity, grid) for date, tape in tapes.items()}
            group[arm] = {"summary": aggregate(rows, grid), "rows": rows, "common_opening": common}
    return {"version": plan["version"], "freeze_sha256": pin, "excluded": upper["excluded"], "by_gate": outcomes}


def manifest(plan):
    return {"version": plan["version"], "before_first_terminal_tolerance_scores": True,
            "files_sha256": {f: digest(HERE / f) for f in FILES}}


def frozen(plan, pin):
    path = HERE / "freeze.json"
    need(pin == digest(path) and read(path) == manifest(plan), "external pin and unchanged tolerance method")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=("freeze", "capture", "replay"))
    p.add_argument("--freeze-sha256")
    args = p.parse_args()
    plan = read(HERE / "protocol.json")
    source = bind(plan)

    def store(path, record):
        data = encode(record)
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
    results = HERE / "results"
    if args.action == "capture":
        results.mkdir()
    store(results / "first-attempt.json", {"exclusive": True, "freeze_sha256": pin})
    store(results / "study.json", analyze(plan, source, pin))
    print(json.dumps({"status": "PASS", "study_sha256": digest(results / "study.json")}))


if __name__ == "__main__":
    main()
