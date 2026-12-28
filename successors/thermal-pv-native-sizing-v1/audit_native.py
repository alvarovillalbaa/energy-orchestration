"""Independently decode the source and reconstruct backward stock bounds."""

import argparse
import csv
from datetime import datetime
from fractions import Fraction as Q
import gzip
from math import lcm

from run_native import admit, arguments, bind, encode, evaluate, need, recorded


def literal_profiles(path, exchange):
    calendar = {name: [None] * 8640 for name, _ in exchange["dates"]}
    source_rows = 0
    prev = None
    with gzip.open(path, "rt", encoding="ascii", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        need(reader.fieldnames == ["source_time", "signed_total_mW"], "literal projection columns")
        for row in reader:
            stamp = datetime.fromisoformat(row["source_time"])
            need(stamp.tzinfo is None and stamp.microsecond == 0 and stamp.second % 10 == 0
                 and (prev is None or stamp > prev), "native order and grid")
            source_rows += 1
            prev = stamp
            day = calendar.get(stamp.date().isoformat())
            if day is not None and row["signed_total_mW"]:
                pos = (60 * stamp.hour + stamp.minute) * 6 + stamp.second // 10
                day[pos] = max(int(row["signed_total_mW"]), 0)
    admitted = {}
    accepted = 0
    for name, entries in exchange["dates"]:
        values = calendar[name]
        output = []
        for start, saved in zip(range(0, 8550, 90), entries, strict=True):
            required = values[start:start + 91]
            missing = None in required
            need(missing == (saved is None), "literal quarter attendance")
            if not missing:
                block = tuple(required[:-1])
                need([sum(block), min(block), max(block)] == saved[:3], "literal quarter sum and extrema")
                output.append(block)
                accepted += 1
        if len(output) == 95:
            admitted[name] = (*output, (0,) * 90)
    return admitted, {"projected_rows_checked": source_rows, "accepted_quarters_checked": accepted}


def backwards(increments, scale):
    running = required = drawdown = headroom = 0
    for delta in reversed(increments):
        running += delta
        required = max(0, required - delta)
        drawdown = max(drawdown, required)
        headroom = max(headroom, -running)
    return {"unbounded_increment_kWh": Q(running, scale), "opening_floor_kWh": Q(required, scale),
            "drawdown_kWh": Q(drawdown, scale), "terminal_headroom_kWh": Q(headroom, scale)}


def backward_native(quarters, loads, cap, plant):
    differences = [cap - load for load in loads]
    scale = lcm(10**6, plant.charge.denominator, *(s.denominator for s in differences))
    offset = scale // 10**6
    charge_ceiling = int(plant.charge * scale) * 81
    full = []
    quarter_totals = []
    least = 0
    for available, diff in zip(quarters, differences, strict=True):
        origin = int(scale * diff)
        slacks = [origin + offset * value for value in available]
        least = min(least, min(slacks))
        increments = [min(charge_ceiling, 81 * slack, 100 * slack) for slack in slacks]
        full.extend(increments)
        quarter_totals.append(sum(increments))
    unit = scale * 32400
    return Q(-least, scale), backwards(quarter_totals, unit), backwards(full, unit)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    arguments(cli)
    cli.add_argument("--freeze-sha256", required=True)
    cli.add_argument("--study-sha256", required=True)
    args = cli.parse_args()
    *inputs, freeze = bind(args.thermal_root, args.solar_root)
    marker = admit(freeze, args.freeze_sha256)
    saved = recorded(marker, args.study_sha256)
    expected = evaluate(*inputs, marker, reader=literal_profiles, solver=backward_native)
    need(encode(expected) == encode(saved), "byte-identical native sizing from independent paths and bounds")
    cases = sum(len(row["cases"]) for row in saved["rows"])
    result = {"status": "PASS", "study_sha256": args.study_sha256, **saved["source_counts"],
              "exact_native_case_bounds": cases, "ordered_native_increments_checked": cases * 192 * 90}
    print(encode(result).decode(), end="")


if __name__ == "__main__":
    main()
