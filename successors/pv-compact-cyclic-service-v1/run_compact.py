"""Freeze and replay the dispatch consumer of the EN-01 summary exchange."""

import argparse
from collections import Counter
from fractions import Fraction as Q
from hashlib import sha256
import json
from pathlib import Path
import sys

from compact import compress_groups, need, read_schedule

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
WORKSPACE = OWNER.parent
ROBUST = HERE.with_name("pv-summary-bounds-v1")
CYCLIC = HERE.with_name("pv-cyclic-resolution-v1")
sys.path[:0] = [str(CYCLIC), str(ROBUST)]
from cyclic import Grid, maximize
from robust import extreme_counts, gates, optimize

METHOD = ("README.md", "protocol.json", "compact.py", "run_compact.py", "audit_compact.py", "tests/test_compact.py")
ARTIFACT = "solar-capture/successors/pv-compact-dispatch-exchange-v1/quarters.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
ARMS = ("mean", "attained_extrema", "bands_256")


def encoded(document):
    return (json.dumps(document, sort_keys=True, separators=(",", ":"), default=str, allow_nan=False) + "\n").encode()


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def claim(path, document):
    with path.open("xb") as stream:
        stream.write(encoded(document))


def bind(exchange):
    plan = read(HERE / "protocol.json")
    need(digest(exchange) == plan["exchange_sha256"], "pinned EN-01 exchange payload")
    for locator, pin in plan["parent_files_sha256"].items():
        need(digest(OWNER / locator) == pin, f"unchanged previous dispatch method {locator}")
    spec = read(CYCLIC / "protocol.json")
    need(all(plan[k] == spec[k] for k in ("native_seconds", "usable_stock_Wh", "round_trip_efficiency",
                                         "directional_cap_W", "fraction_scale")), "matched previous battery plant")
    parsed = read(exchange)
    admitted, excluded = read_schedule(parsed, plan, plan["source"])
    need(len(admitted) + len(excluded) == 92, "complete source date inventory")
    efficiency = Q(plan["round_trip_efficiency"])
    n = plan["target_seconds"] // plan["native_seconds"]
    grid = Grid(plan["fraction_scale"], n, plan["native_seconds"], efficiency.numerator, efficiency.denominator)
    freeze = {"version": plan["version"], "exchange_sha256": plan["exchange_sha256"], "source": plan["source"],
              "files_sha256": {p: digest(HERE / p) for p in METHOD}}
    return plan, grid, admitted, excluded, freeze


def admit(freeze, pin):
    need(digest(FREEZE) == pin and read(FREEZE) == freeze, "externally pinned compact dispatch method")
    return {"version": freeze["version"], "freeze_sha256": pin, "exclusive_first_capture": True}


def recorded(marker, outcome):
    file = OUT / "study.json"
    need(read(OUT / "first-attempt.json") == marker, "original dispatch capture")
    need(digest(file) == outcome, "externally pinned compact dispatch study")
    return read(file)


def cases(rows, grid, extremize=extreme_counts):
    scale = grid.bins * grid.fraction_steps
    return [[(previous, compress_groups(blocks[i], extremize, scale))
             for previous, _, blocks in rows] for i in range(len(ARMS))]


def facts(bound, cap, stock, grid, reasons=gates):
    if bound is None:
        return None
    return {
        "minimum_replenishment_Wh": Q(bound.replenishment, grid.energy_units_per_Wh),
        "maximum_required_stock_Wh": None if bound.stock_required is None else Q(bound.stock_required, grid.energy_units_per_Wh),
        "maximum_discharge_W": Q(bound.discharge, grid.power_units_per_W),
        "blockers": reasons(bound, cap, stock),
    }


def aggregate(results, lattice):
    columns = {arm: [r["arms"][arm]["basis_points"] for r in results] for arm in ARMS}
    columns["constant_mean_ceiling"] = [r["constant_mean_ceiling_basis_points"] for r in results]
    return {
        "mean_basis_points": {k: Q(sum(v), len(v)) for k, v in columns.items()},
        "zero_service_days": {k: v.count(0) for k, v in columns.items()},
        "full_service_days": {k: v.count(lattice) for k, v in columns.items()},
        "band_improved_dates": sum(b > a for a, b in zip(columns["attained_extrema"], columns["bands_256"], strict=True)),
        "highest_band_gain_basis_points": max(b - a for a, b in zip(columns["attained_extrema"], columns["bands_256"], strict=True)),
        "next_blockers": {arm: dict(Counter(b for row in results if row["arms"][arm]["next"]
                                           for b in row["arms"][arm]["next"]["blockers"])) for arm in ARMS},
    }


def evaluate(plan, grid, admitted, excluded, pin):
    output = {str(cap): [] for cap in plan["directional_cap_W"]}
    stock_Wh = Q(plan["usable_stock_Wh"])
    stock = stock_Wh * grid.energy_units_per_Wh
    need(stock.denominator == 1, "exact storage lattice")
    for date, rows in admitted.items():
        arms = cases(rows, grid)
        coarse = [(power * grid.fraction_steps, previous) for previous, power, _ in rows]
        for cap_W in plan["directional_cap_W"]:
            cap = cap_W * grid.power_units_per_W
            ceiling = maximize(coarse, cap_W, stock_Wh, grid.bins, grid)[0]
            values = {}
            for key, arm in zip(ARMS, arms, strict=True):
                level, floor, refusal = optimize(arm, cap, stock.numerator, grid)
                values[key] = {"basis_points": level, "floor": facts(floor, cap, stock, grid),
                               "next": facts(refusal, cap, stock, grid)}
            ordered = [v["basis_points"] for v in values.values()] + [ceiling]
            need(ordered == sorted(ordered), "nested information and constant-profile ceiling")
            output[str(cap_W)].append({"date": date, "constant_mean_ceiling_basis_points": ceiling, "arms": values})
    return {"version": plan["version"], "freeze_sha256": pin, "exchange_sha256": plan["exchange_sha256"],
            "excluded_missing_quarter_indices": excluded, "admitted_dates": len(admitted),
            "by_gate_W": {gate: {"dates": rows, "summary": aggregate(rows, grid.fraction_steps)} for gate, rows in output.items()}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("seal", "capture", "replay"))
    parser.add_argument("--exchange", type=Path, default=WORKSPACE / ARTIFACT)
    parser.add_argument("--freeze-sha256")
    parser.add_argument("--study-sha256")
    args = parser.parse_args()
    *inputs, freeze = bind(args.exchange)
    if args.action == "seal":
        need(not OUT.exists(), "fresh compact dispatch study")
        claim(FREEZE, freeze)
        print(digest(FREEZE))
        return
    marker = admit(freeze, args.freeze_sha256)
    if args.action == "capture":
        OUT.mkdir()
        claim(OUT / "first-attempt.json", marker)
    else:
        recorded(marker, args.study_sha256)
    document = evaluate(*inputs, args.freeze_sha256)
    file = OUT / "study.json"
    if args.action == "capture":
        claim(file, document)
    else:
        need(file.read_bytes() == encoded(document), "byte-identical compact dispatch replay")
    print(digest(file))


if __name__ == "__main__":
    main()
