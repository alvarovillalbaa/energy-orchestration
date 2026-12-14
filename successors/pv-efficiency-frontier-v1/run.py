"""Capture or replay the continuous efficiency certificates on matched PV schedules."""

import argparse
from fractions import Fraction as Q
from hashlib import sha256
import json
from pathlib import Path
import runpy
import sys

from frontier import bounds, compile_tape, interval_sum, point, require, stock_witness


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
MATCHED = HERE.parent / "pv-matched-service-v1"
CARRY = HERE.parent / "pv-stock-carry-v1"
CELL = ROOT / "storage-density/successors/m50-energy-recovery-v1"
FROZEN = ("README.md", "protocol.json", "frontier.py", "run.py", "tests/test_frontier.py")
ARMS = ("mean", "matched")


def load(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def encoded(record):
    return (json.dumps(record, sort_keys=True, indent=2, default=str) + "\n").encode()


def verified_inputs(plan):
    for stem, path in (("parent", MATCHED), ("cell", CELL)):
        require(digest(path / "freeze.json") == plan[f"{stem}_freeze_sha256"]
                and digest(path / "results/study.json") == plan[f"{stem}_result_sha256"], "accepted result and freeze")
    parent_freeze = load(MATCHED / "freeze.json")["files_sha256"]
    for name in ("protocol.json", "dispatch.py"):
        require(digest(MATCHED/name) == parent_freeze[name], "unchanged schedule preparation")
    previous = load(MATCHED / "protocol.json")
    require(digest(CARRY / "freeze.json") == previous["carry_parent_freeze_sha256"]
            and digest(CARRY / "results/study.json") == previous["carry_parent_result_sha256"],
            "inherited source and target preparation")
    carry_freeze = load(CARRY / "freeze.json")["files_sha256"]
    for name in ("inputs.py", "inventory.py", "protocol.json"):
        require(digest(CARRY/name) == carry_freeze[name], "unchanged imported producer")
    return previous


def prepare(plan, earlier):
    sys.path.insert(0, str(CARRY))
    from inputs import chains, read_days
    from inventory import POWER_SCALE, setpoints
    match = runpy.run_path(str(MATCHED/"dispatch.py"))["energy_matched"]
    days, _, _ = read_days(load(CARRY/"protocol.json"), ROOT)
    registered = {x["day"]: x for x in load(MATCHED/"results/study.json")["chains"] if x["gap_free_day"]}
    require(set(registered) == {day for day, rows in days.items() if len(rows) == 287} and len(registered) == 57,
            "the same complete-day cohort")
    capacity = Q(plan["deliverable_capacity_Wh"])
    require(capacity == earlier["capacity_Wh"] * Q(earlier["one_way_efficiency"])
            and plan["power_limits_W"] == earlier["directional_power_W"], "same deliverable capacity and power")
    output = []
    for day, reference in sorted(registered.items()):
        group, = chains(days[day])
        require((group[0].second, group[-1].second + 300, len(group)) ==
                (reference["start_second"], reference["stop_second"], reference["windows"]), "same sample support")
        _, means, loss = zip(*(setpoints(r.past) for r in group), strict=True)
        mean_targets = [Q(m, POWER_SCALE) for m in means]
        factor, matched_targets = match(mean_targets, [Q(m, POWER_SCALE) for m in loss])
        require(factor == Q(reference["retrospective_match_scale"]) and sum(mean_targets) == sum(matched_targets),
                "identical daily equal-energy schedule")
        seconds = [r.target for r in group]
        schedules = (mean_targets, matched_targets)
        packed = {}
        for gate in plan["power_limits_W"]:
            arms = reference["scores"][str(gate)]
            volume = sum(mean_targets) / 12_000
            require(volume == Q(arms["preceding_mean"]["scheduled_Wh"])
                    == Q(arms["loss_balanced_chain_matched"]["scheduled_Wh"]), "same scheduled Wh")
            packed[gate] = tuple(compile_tape(seconds, levels, capacity, gate) for levels in schedules)
        output.append((day, reference, packed))
    return output


def evaluate(power, efficiency, records, ticks, baseline):
    cells = {arm: [] for arm in ARMS}
    differences = []
    for _, reference, tapes in records:
        values = []
        for arm, tape, label in zip(ARMS, tapes[power], ("preceding_mean", "loss_balanced_chain_matched"), strict=True):
            value, slope = point(tape, efficiency)
            require(slope >= 0 and value == stock_witness(tape, efficiency), "exact independent stock witness")
            if efficiency == baseline:
                require(value == Q(reference["scores"][str(power)][label]["served_Wh"]), "accepted 81% delivery")
            cells[arm].append((value, slope))
            values.append(value)
        differences.append(values[1] - values[0])
    summary = {}
    for arm, readings in cells.items():
        values, slopes = zip(*readings, strict=True)
        summary[arm] = {"value": interval_sum(values, ticks), "slope": interval_sum(slopes, ticks)}
    return {**summary, "difference_Wh": interval_sum(differences, ticks),
            "days_matched_larger": sum(x > 0 for x in differences),
            "days_mean_larger": sum(x < 0 for x in differences), "days_tied": sum(x == 0 for x in differences)}


def cover(power, plan, records, anchors):
    points = {}
    certificates = []
    width = Q(plan["minimum_refinement_width"])
    budget = plan["maximum_evaluated_points_per_power"]

    def at(efficiency):
        if efficiency not in points:
            points[efficiency] = evaluate(power, efficiency, records, plan["outward_ticks_per_Wh"], anchors[0])
        return points[efficiency]

    for anchor in anchors:
        at(anchor)
    pending = list(reversed(list(zip(anchors, anchors[1:]))))
    while pending:
        left, right = pending.pop()
        certificate = bounds(left, right, at(left), at(right))
        low, high = certificate["difference_Wh"]
        if low > 0:
            status = "matched_larger"
        elif high < 0:
            status = "mean_larger"
        elif low == high == 0:
            status = "tied_throughout"
        elif right - left <= width or len(points) >= budget:
            status = "unresolved_width" if right - left <= width else "unresolved_budget"
        else:
            mid = (left + right) / 2
            at(mid)
            pending.extend(((mid, right), (left, mid)))
            continue
        certificate["status"] = status
        certificates.append(certificate)
        for x in (left, right):
            value = at(x)["difference_Wh"]
            require(low <= value[1] and value[0] <= high, "contrast enclosure intersects exact endpoint bounds")
    require(certificates[0]["interval"][0] == anchors[0] and certificates[-1]["interval"][1] == anchors[-1]
            and all(a["interval"][1] == b["interval"][0] for a, b in zip(certificates, certificates[1:])),
            "complete ordered continuous cover")
    return {"points": {str(x): y for x, y in sorted(points.items())}, "cover": certificates,
            "daily_witnesses": len(points) * len(records) * len(ARMS)}


def calculate(plan, pin):
    earlier = verified_inputs(plan)
    anchors = tuple(map(Q, plan["round_trip_anchors"]))
    require(tuple(sorted(set(anchors))) == anchors and anchors[0] == Q(earlier["one_way_efficiency"]) ** 2
            and anchors[-1] <= 1, "ordered interval and preserved base case")
    cell = load(CELL/"results/study.json")
    rates = [Q(r["recovery"]["ratio"]) for r in cell["cycles"] if r["status"] == "return_observed"]
    require(len(rates) == 9 and anchors[0] <= min(rates) <= max(rates) <= anchors[-1], "numeric cell evidence coverage")
    records = prepare(plan, earlier)
    results = {str(p): cover(p, plan, records, anchors) for p in plan["power_limits_W"]}
    return {"status": "PASS", "version": plan["version"], "freeze_sha256": pin,
            "complete_days": len(records), "cell_terminal_ratio_range": [min(rates), max(rates)],
            "daily_stock_witnesses": sum(x["daily_witnesses"] for x in results.values()), "power": results}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("freeze", "capture", "replay"))
    cli.add_argument("--freeze-sha256")
    args = cli.parse_args()
    plan = load(HERE/"protocol.json")
    freeze = HERE/"freeze.json"
    manifest = {"version": plan["version"], "before_first_efficiency_frontier": True,
                "files_sha256": {name: digest(HERE/name) for name in FROZEN}}
    if args.action == "freeze":
        verified_inputs(plan)
        with freeze.open("xb") as stream:
            stream.write(encoded(manifest))
        print(digest(freeze))
        return
    pin = args.freeze_sha256
    require(digest(freeze) == pin and load(freeze) == manifest, "external pin and frozen frontier")
    out = HERE/"results"
    if args.action == "capture":
        out.mkdir()
        with (out/"first-attempt.json").open("xb") as stream:
            stream.write(encoded({"freeze_sha256": pin, "exclusive": True}))
    body = encoded(calculate(plan, pin))
    result = out/"study.json"
    if args.action == "capture":
        with result.open("xb") as stream:
            stream.write(body)
    else:
        require(result.read_bytes() == body, "byte-identical efficiency frontier")
    print(json.dumps({"status": "PASS", "freeze_sha256": pin, "study_sha256": digest(result)}))


if __name__ == "__main__":
    main()
