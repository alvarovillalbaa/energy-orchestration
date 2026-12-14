"""Capture or replay midnight inventory and its continuous service comparison."""

import argparse
import importlib.util
from datetime import date
from fractions import Fraction as Q
from hashlib import sha256
import json
from pathlib import Path
import sys
import runpy

from chronology import FIVE, connect, rebuild, require
from sweep import segment


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
FRONTIER = HERE.parent / "pv-efficiency-frontier-v1"
MATCHED = HERE.parent / "pv-matched-service-v1"
CARRY = HERE.parent / "pv-stock-carry-v1"
FROZEN = ("README.md", "protocol.json", "chronology.py", "sweep.py", "run.py", "tests/test_midnight.py")
ARMS = ("mean", "matched")
MODES = ("reset", "carry")


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def load(path):
    return json.loads(path.read_bytes())


def encoded(value):
    return (json.dumps(value, sort_keys=True, indent=2, default=str) + "\n").encode()


def inputs(plan):
    freeze = FRONTIER / "freeze.json"
    require(digest(freeze) == plan["frontier_freeze_sha256"]
            and digest(FRONTIER / "results/study.json") == plan["frontier_result_sha256"], "bound efficiency frontier")
    for name in ("run.py", "frontier.py", "protocol.json"):
        require(digest(FRONTIER / name) == load(freeze)["files_sha256"][name], "unchanged frontier implementation")
    sys.path.insert(0, str(FRONTIER))
    spec = importlib.util.spec_from_file_location("frozen_efficiency_frontier", FRONTIER / "run.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    base = load(FRONTIER / "protocol.json")
    module.verified_inputs(base)
    return module, base


def tapes(plan, base, module):
    sys.path.insert(0, str(CARRY))
    from inputs import chains, read_days
    from inventory import POWER_SCALE, setpoints

    p = load(CARRY / "protocol.json")
    old, _, _ = read_days(p, ROOT)
    original = load(MATCHED / "results/study.json")
    accepted = {(row["day"], row["start_second"]): row for row in original["chains"]}
    match = runpy.run_path(str(MATCHED / "dispatch.py"))["energy_matched"]
    first, end = (date.fromisoformat(plan[key]) for key in ("source_start", "source_end_exclusive"))
    rows, added, omitted = rebuild(ROOT / p["projection"], first, end, old, chains, accepted,
                                   setpoints, POWER_SCALE, match)
    original_check = module.prepare(base, load(MATCHED/"protocol.json"))
    for power in base["power_limits_W"]:
        baseline = module.evaluate(power, Q(81, 100), original_check, base["outward_ticks_per_Wh"], Q(81, 100))
        saved = load(FRONTIER / "results/study.json")["power"][str(power)]["points"]["81/100"]
        require(encoded(baseline) == encoded(saved), "identical original full-day rank and value")
    packed = []
    previous_end = None
    capacity = Q(base["deliverable_capacity_Wh"])
    for row in rows:
        starts, targets, means, balanced = zip(*row, strict=True)
        start, stop = starts[0], starts[-1] + FIVE
        linked = connect(previous_end, start)
        require(not linked or start.date() != (start-FIVE).date(), "consecutive segment boundaries are midnight")
        arms = {p: tuple(module.compile_tape(targets, levels, capacity, p) for levels in (means, balanced))
                for p in base["power_limits_W"]}
        packed.append((start.isoformat(), stop.isoformat(), linked, len(row), arms))
        previous_end = stop
    require(sum(row[3] for row in packed) == original["counts"]["complete_windows"] + len(added),
            "known windows plus observed midnight windows")
    return packed, added, omitted


def evaluate(efficiency, power, segments, scale, interval_sum):
    table = {mode: {arm: {"value": [], "slope": []} for arm in ARMS} for mode in MODES}
    states = dict.fromkeys(ARMS, (Q(0), Q(0)))
    reset_end = dict.fromkeys(ARMS, Q(0))
    audit = {name: {"positive_links": 0, "discarded": [], "gains": [], "maximum_link_Wh": Q(0)} for name in ARMS}
    ledger = []
    for start, stop, linked, windows, tapes in segments:
        current = {}
        for name, tape in zip(ARMS, tapes[power], strict=True):
            opening = states[name] if linked else (Q(0), Q(0))
            reset, reset_slope, reset_stock = segment(tape, efficiency, (Q(0), Q(0)))
            carry, carry_slope, end = segment(tape, efficiency, opening)
            gain = carry - reset
            require(0 <= gain <= opening[0], "local carry gain bounded by admitted opening stock")
            discarded = reset_end[name] if linked else Q(0)
            states[name], reset_end[name] = end, reset_stock[0]
            a = audit[name]
            a["positive_links"] += opening[0] > 0
            a["maximum_link_Wh"] = max(a["maximum_link_Wh"], opening[0])
            a["discarded"].append(discarded)
            a["gains"].append(gain)
            for mode, value, slope in (("reset", reset, reset_slope), ("carry", carry, carry_slope)):
                table[mode][name]["value"].append(value)
                table[mode][name]["slope"].append(slope)
            current[name] = {"opening_carry_Wh": opening[0], "reset_discard_Wh": discarded,
                             "reset_served_Wh": reset, "carry_served_Wh": carry,
                             "carry_end_Wh": end[0], "reset_end_Wh": reset_stock[0]}
        ledger.append({"start": start, "stop": stop, "windows": windows, "midnight_link": linked, "arms": current})
    for a in audit.values():
        require(sum(a["gains"]) <= sum(a["discarded"]), "global carry gain bounded by cumulative reset discard")
        a["aggregate_gain_Wh"] = interval_sum(a.pop("gains"), scale)
        a["aggregate_reset_discard_Wh"] = interval_sum(a.pop("discarded"), scale)
    summary = {}
    for mode in MODES:
        distribution = table[mode]
        diffs = [b - a for a, b in zip(distribution["mean"]["value"], distribution["matched"]["value"], strict=True)]
        summary[mode] = {arm: {key: interval_sum(value, scale) for key, value in distribution[arm].items()} for arm in ARMS}
        summary[mode]["matched_minus_mean_Wh"] = interval_sum(diffs, scale)
    return {"curves": summary, "carry": audit, "segments": ledger}


def cover(base, power, parts, module):
    anchors = tuple(map(Q, base["round_trip_anchors"]))
    width = Q(base["minimum_refinement_width"])
    scale = base["outward_ticks_per_Wh"]
    points = {}
    intervals = []

    def at(value):
        if value not in points:
            points[value] = evaluate(value, power, parts, scale, module.interval_sum)
        return points[value]

    for value in anchors:
        at(value)
    pending = list(reversed(list(zip(anchors, anchors[1:]))))
    while pending:
        a, b = pending.pop()
        left, right = at(a)["curves"], at(b)["curves"]
        bands = {name: module.bounds(a, b, left[name], right[name]) for name in MODES}
        for band in bands.values():
            low, high = band["difference_Wh"]
            band["sign"] = "negative" if high < 0 else "positive" if low > 0 else (
                "zero" if low == high == 0 else "unresolved")
        if (any(band["sign"] == "unresolved" for band in bands.values())
                and b-a > width and len(points) < base["maximum_evaluated_points_per_power"]):
            mid = (a + b) / 2
            at(mid)
            pending.extend(((mid, b), (a, mid)))
            continue
        intervals.append({"interval": [a, b], "modes": bands})
    require(intervals[0]["interval"][0] == anchors[0] and intervals[-1]["interval"][1] == anchors[-1]
            and all(a["interval"][1] == b["interval"][0] for a, b in zip(intervals, intervals[1:])),
            "gapless parameter cover")
    return {"points": {str(k): v for k, v in sorted(points.items())}, "cover": intervals}


def calculate(plan, pin):
    module, base = inputs(plan)
    segments, added, omitted = tapes(plan, base, module)
    return {"status": "PASS", "version": plan["version"], "freeze_sha256": pin,
            "admitted_midnight_dates": added, "omitted_midnight_dates": omitted,
            "counts": {"calendar_segments": len(segments), "midnight_links": sum(row[2] for row in segments),
                       "supported_windows": sum(row[3] for row in segments)},
            "power": {str(p): cover(base, p, segments, module) for p in base["power_limits_W"]}}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("freeze", "capture", "replay"))
    cli.add_argument("--freeze-sha256")
    args = cli.parse_args()
    plan = load(HERE/"protocol.json")
    freeze = HERE/"freeze.json"
    manifest = {"version": plan["version"], "before_first_midnight_comparison": True,
                "files_sha256": {name: digest(HERE/name) for name in FROZEN}}
    if args.action == "freeze":
        inputs(plan)
        with freeze.open("xb") as stream:
            stream.write(encoded(manifest))
        print(digest(freeze))
        return
    pin = args.freeze_sha256
    require(digest(freeze) == pin and load(freeze) == manifest, "external pin and frozen midnight comparison")
    out = HERE/"results"
    if args.action == "capture":
        out.mkdir()
        with (out/"first-attempt.json").open("xb") as stream:
            stream.write(encoded({"freeze_sha256": pin, "exclusive": True}))
    body = encoded(calculate(plan, pin))
    dest = out/"study.json"
    if args.action == "capture":
        with dest.open("xb") as stream:
            stream.write(body)
    else:
        require(body == dest.read_bytes(), "exact midnight replay")
    print(json.dumps({"status": "PASS", "freeze_sha256": pin, "study_sha256": digest(dest)}))


if __name__ == "__main__":
    main()
