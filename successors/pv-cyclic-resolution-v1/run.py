"""Replay the finest admitted PV data at two matched accounting resolutions."""

import argparse
from collections import Counter
import csv
from datetime import date, timedelta
from fractions import Fraction as Q
import gzip
from hashlib import sha256
import json
from pathlib import Path

from cyclic import Grid, blockers, greedy_witness, maximize, tape


HERE = Path(__file__).resolve().parent
WORKSPACE = HERE.parents[2]
PRODUCER = WORKSPACE / "solar-capture"
SOURCE = PRODUCER / "successors/pv-ten-second-ramps-v1"
RECEIPT = PRODUCER / "docs/results/2026/11-25/pv-ten-second-ramps-verification.json"
FILES = ("README.md", "protocol.json", "cyclic.py", "run.py", "audit.py", "tests/test_cyclic.py")


def require(ok, label):
    if not ok:
        raise ValueError(label)


def load(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def bind(plan):
    require(digest(RECEIPT) == plan["producer_receipt_sha256"], "pinned EN-01 receipt")
    receipt = load(RECEIPT)
    require(receipt["status"] == "PASS" and receipt["version"] == plan["producer_version"]
            and receipt["dataset_doi"] == plan["dataset_doi"], "matching source version and DOI")
    projection = SOURCE / "power.csv.gz"
    for name, key in (("source-manifest.json", "source_manifest_sha256"), ("freeze.json", "freeze_sha256"),
                      ("power.csv.gz", "projection_sha256")):
        require(digest(SOURCE / name) == receipt[key], f"unchanged EN-01 {name}")
    require(plan["projection_sha256"] == receipt["projection_sha256"], "same input projection pin")
    return projection


def read_days(projection, plan):
    first, end = map(date.fromisoformat, (plan["first_day"], plan["end_exclusive"]))
    dates = [(first + timedelta(days=i)).isoformat() for i in range(-1, (end - first).days)]
    step = plan["native_seconds"]
    slots = 86400 // step
    days = {d: [None] * slots for d in dates}
    seen = {d: bytearray(slots) for d in dates}
    with gzip.open(projection, "rt", encoding="ascii", newline="") as src:
        records = csv.reader(src, strict=True)
        require(next(records) == plan["projection_columns"], "pinned projection schema")
        for label, value in records:
            day, clock = label.split()
            if day not in days:
                continue
            h, m, s = map(int, clock.split(":"))
            require(0 <= h < 24 and 0 <= m < 60 and 0 <= s < 60 and s % step == 0, "native source clock")
            index = (h * 3600 + m * 60 + s) // step
            require(not seen[day][index], "unique native timestamp")
            seen[day][index] = 1
            days[day][index] = max(0, int(value)) if value else None
    return dates, days


def describe(result, cap_W, stock_Wh, grid):
    if result is None:
        return None
    unit = grid.energy_units_per_Wh
    return {"net_possible_Wh": Q(result.total, unit),
            "minimum_cyclic_stock_Wh": None if result.required is None else Q(result.required, unit),
            "peak_discharge_W": Q(result.max_deficit, grid.power_units_per_W),
            "blocked_by": blockers(result, cap_W * grid.power_units_per_W, stock_Wh * unit)}


def case(power, limit, stock, count, grid):
    best, low, high, full, _ = maximize(power, limit, stock, count, grid)
    attained = greedy_witness(power, best, limit, stock, count, grid, low)
    return {"maximum_basis_points": best, "feasible": describe(low, limit, stock, grid),
            "next_infeasible": describe(high, limit, stock, grid), "full_service": describe(full, limit, stock, grid),
            "witness": attained}


def summary(rows):
    paired = [(r["ten_second"], r["energy_preserving_five_minute"]) for r in rows]
    differences = [c["maximum_basis_points"] - f["maximum_basis_points"] for f, c in paired]
    require(all(d >= 0 for d in differences), "coarse model is a relaxation of finer delivery")
    return {"complete_days": len(paired), "coarse_strictly_more_days": sum(d > 0 for d in differences),
            "max_gap_basis_points": max(differences), "mean_gap_basis_points": Q(sum(differences), len(differences)),
            "coarse_only_full_days": sum(not c["full_service"]["blocked_by"] and bool(f["full_service"]["blocked_by"])
                                         for f, c in paired),
            "fine_full_days": sum(not f["full_service"]["blocked_by"] for f, _ in paired),
            "coarse_full_days": sum(not c["full_service"]["blocked_by"] for _, c in paired),
            "fine_next_blockers": Counter(k for f, _ in paired if f["next_infeasible"] for k in f["next_infeasible"]["blocked_by"]),
            "coarse_next_blockers": Counter(k for _, c in paired if c["next_infeasible"] for k in c["next_infeasible"]["blocked_by"])}


def study(projection, plan, pin):
    native, target = plan["native_seconds"], plan["target_seconds"]
    efficiency = Q(plan["round_trip_efficiency"])
    require(3600 % native == target % native == 86400 % target == 0 and 0 < efficiency <= 1, "exact bin and loss model")
    grid = Grid(plan["fraction_scale"], target // native, native, efficiency.numerator, efficiency.denominator)
    stock = Q(plan["usable_stock_Wh"])
    limits = plan["directional_cap_W"]
    cases, excluded = {str(k): [] for k in limits}, []
    dates, days = read_days(projection, plan)
    for previous, day in zip(dates, dates[1:]):
        powers, history = days[day], days[previous][-grid.bins:]
        missing, missing_history = powers.count(None), history.count(None)
        if missing or missing_history:
            excluded.append({"date": day, "missing_day_bins": missing, "missing_midnight_history_bins": missing_history})
            continue
        fine, coarse = tape(powers, history, grid)
        for limit in limits:
            cases[str(limit)].append({"date": day, "ten_second": case(fine, limit, stock, 1, grid),
                "energy_preserving_five_minute": case(coarse, limit, stock, grid.bins, grid)})
    require(len(dates) == 63 and all(len(rows) + len(excluded) == 62 for rows in cases.values()), "all July and August dates")
    return {"version": plan["version"], "status": "PASS", "freeze_sha256": pin, "excluded": excluded,
            "by_power_W": {k: {"rows": rows, "summary": summary(rows)} for k, rows in cases.items()}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("freeze", "capture", "replay"))
    parser.add_argument("--freeze-sha256")
    args = parser.parse_args()
    plan = load(HERE / "protocol.json")
    projection = bind(plan)
    freeze = HERE / "freeze.json"
    payload = {"version": plan["version"], "frozen_before_first_cyclic_resolution_scores": True,
               "files_sha256": {file: digest(HERE / file) for file in FILES}}

    def encode(record):
        return (json.dumps(record, default=str, sort_keys=True, separators=(",", ":")) + "\n").encode()

    if args.action == "freeze":
        with freeze.open("xb") as writer:
            writer.write(encode(payload))
        print(digest(freeze))
        return
    pin = args.freeze_sha256
    require(pin == digest(freeze) and load(freeze) == payload, "external pin and unchanged source or protocol")
    out = HERE / "results"
    if args.action == "capture":
        out.mkdir()

    def keep(name, record):
        body = encode(record)
        path = out / name
        if args.action == "capture":
            with path.open("xb") as writer:
                writer.write(body)
        else:
            require(path.read_bytes() == body, f"byte-identical {name}")

    keep("first-attempt.json", {"freeze_sha256": pin, "exclusive": True})
    report = study(projection, plan, pin)
    keep("study.json", report)
    print(json.dumps({"status": "PASS", "excluded_days": len(report["excluded"]),
                      "study_sha256": digest(out / "study.json")}))


if __name__ == "__main__":
    main()
