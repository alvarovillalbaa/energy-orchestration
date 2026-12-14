"""Capture and replay matched-energy PV service on the pinned cohort."""

import argparse
import csv
import gzip
from fractions import Fraction as Q
from hashlib import sha256
import json
from math import ceil, floor
from pathlib import Path
from statistics import median
import sys

from dispatch import energy_matched, require, score


HERE = Path(__file__).resolve().parent
FROZEN = ("README.md", "protocol.json", "dispatch.py", "run.py", "tests/test_dispatch.py")


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def load(path):
    return json.loads(path.read_bytes())


def encoded(obj):
    return (json.dumps(obj, sort_keys=True, separators=(",", ":"), default=str) + "\n").encode()


def parent_inputs(plan):
    carry = HERE.parent / "pv-stock-carry-v1"
    freeze = carry / "freeze.json"
    result = carry / "results/study.json"
    require(digest(freeze) == plan["carry_parent_freeze_sha256"]
            and digest(result) == plan["carry_parent_result_sha256"], "accepted carried-inventory result and freeze")
    payload = load(freeze)
    for path in ("inputs.py", "inventory.py", "protocol.json"):
        require(digest(carry / path) == payload["files_sha256"][path], f"same input and schedule implementation {path}")
    return carry, load(carry / "protocol.json"), load(result)


def calibration_scale(plan, root, previous, setpoints):
    first, last = plan["calibration_dates"]
    projection = root / previous["projection"]
    producer = load(root / previous["producer_result"])
    expected = {day: stats for day, stats in producer["source_dispositions"].items() if stats["split"] == "calibration"}
    require(len(expected) == 15 and (min(expected), max(expected)) == (first, last), "fixed June calibration dates")
    tape = {day: [None] * 8640 for day in expected}
    with gzip.open(projection, "rt", encoding="ascii", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        require(reader.fieldnames == ["source_time", "signed_total_mW"], "inherited tape units and fields")
        for row in reader:
            day, stamp = row["source_time"].split()
            if day in tape and row["signed_total_mW"]:
                h, m, s = map(int, stamp.split(":"))
                offset = h * 360 + m * 6 + s // 10
                require(s % 10 == 0 and tape[day][offset] is None, "unique calibration bin")
                tape[day][offset] = max(0, int(row["signed_total_mW"]))
    mean_total = balanced_total = total = 0
    per_day = {}
    for day, points in sorted(tape.items()):
        admitted = 0
        for start in range(30, 8640, 30):
            past = points[start - 30:start]
            future = points[start:start + 30]
            if None in past or None in future:
                continue
            _, mean, balance = setpoints(past)
            mean_total += mean
            balanced_total += balance
            admitted += 1
        require(admitted == expected[day]["complete_windows"], "producer calibration-day support")
        per_day[day] = admitted
        total += admitted
    require(total == plan["expected_calibration_windows"] == producer["windows_per_split"]["calibration"],
            "full June calibration support")
    factor = Q(mean_total, balanced_total)
    require(factor * balanced_total == mean_total, "equal June scheduled volumes")
    return factor, per_day


def envelope_total(values, scale):
    return [Q(sum(floor(value * scale) for value in values), scale),
            Q(sum(ceil(value * scale) for value in values), scale)]


def summarize(groups, powers, arms, scale):
    summary = {}
    for power in map(str, powers):
        summary[power] = {}
        for arm in arms:
            rows = [g["scores"][power][arm] for g in groups]
            series = [r["unmet_Wh"] for r in rows]
            fields = ("scheduled_Wh", "served_Wh", "unmet_Wh", "direct_Wh", "battery_output_Wh",
                      "spill_Wh", "loss_Wh", "terminal_stock_Wh")
            summary[power][arm] = {
                "full_service_chains": sum(x == 0 for x in series),
                "median_unmet_Wh": median(series),
                "maximum_unmet_Wh": max(series),
                "total_intervals_Wh": {field: envelope_total([row[field] for row in rows], scale) for field in fields},
            }
    return summary


def calculate(plan, root, pin):
    carry, previous, accepted = parent_inputs(plan)
    require(previous["one_way_efficiency"] == plan["one_way_efficiency"] == "9/10"
            and previous["capacity_gate_Wh"] == plan["capacity_Wh"]
            and previous["directional_power_gates_W"] == plan["directional_power_W"], "same battery assumptions")
    sys.path.insert(0, str(carry))
    from inputs import chains, read_days
    from inventory import POWER_SCALE, setpoints

    days, dispositions, _ = read_days(previous, root)
    factor, june = calibration_scale(plan, root, previous, setpoints)
    parent_days = {row["day"]: row for row in accepted["days"]}
    require(set(days) == set(parent_days), "same held-out period")
    arms = plan["schedules"]
    ledger = []
    for day, windows in days.items():
        complete = len(windows) == 287
        parent_day = parent_days[day]
        require(complete == parent_day["gap_free_scored_day"]
                and dispositions[day] == parent_day["source_dispositions"], "unchanged source support")
        for group, archived_chain in zip(chains(windows), parent_day["chains"], strict=True):
            require((group[0].second, group[-1].second + 300, len(group)) == (
                archived_chain["start_second"], archived_chain["stop_second"], archived_chain["windows"]),
                "same uninterrupted chain")
            _, means, loss = zip(*(setpoints(row.past) for row in group), strict=True)
            mean_mw = [Q(m, POWER_SCALE) for m in means]
            balance_mw = [Q(m, POWER_SCALE) for m in loss]
            match, same_energy = energy_matched(mean_mw, balance_mw)
            targets = [mean_mw, balance_mw, [value * factor for value in balance_mw], same_energy]
            require(sum(mean_mw) == sum(same_energy), "equal scheduled energy on each held-out chain")
            slots = [row.target for row in group]
            scores = {}
            for power in plan["directional_power_W"]:
                rows = {arm: score(slots, target, plan["capacity_Wh"], power)
                        for arm, target in zip(arms, targets, strict=True)}
                require(all(row["certified_bins"] == 30 * len(group) for row in rows.values()),
                        "all paths certified on thirty bins per window")
                for current, old in ((arms[0], "previous_mean"), (arms[1], "loss_balanced")):
                    require(rows[current]["scheduled_Wh"] == Q(archived_chain["results"][old]["with_losses"]["scheduled_ac_Wh"]),
                            "exact reproduction of previous scheduling")
                scores[str(power)] = rows
            ledger.append({"day": day, "start_second": group[0].second, "stop_second": group[-1].second + 300,
                           "windows": len(group), "gap_free_day": complete, "retrospective_match_scale": match, "scores": scores})
    full = [g for g in ledger if g["gap_free_day"]]
    counts = {"chains": len(ledger), "gap_free_days": len(full), "complete_windows": sum(g["windows"] for g in ledger)}
    require(all(value == accepted["counts"][k] for k, value in counts.items()), "unchanged held-out denominators")
    power = str(max(plan["directional_power_W"]))
    differences = [g["scores"][power][arms[0]]["unmet_Wh"] - g["scores"][power][arms[-1]]["unmet_Wh"] for g in full]
    scale = plan["aggregate_ticks_per_Wh"]
    primary = {"positive_days": sum(x > 0 for x in differences), "negative_days": sum(x < 0 for x in differences),
               "tied_days": sum(x == 0 for x in differences),
               "aggregate_improvement_Wh": envelope_total(differences, scale)}
    return {
        "version": plan["version"], "dataset_doi": plan["dataset_doi"], "freeze_sha256": pin,
        "counts": counts, "calibration_windows_by_day": june, "june_scale": factor,
        "bin_certificates": counts["complete_windows"] * 30 * len(arms) * len(plan["directional_power_W"]),
        "primary_matched_service": primary,
        "gap_free_summary": summarize(full, plan["directional_power_W"], arms, scale),
        "all_chain_summary": summarize(ledger, plan["directional_power_W"], arms, scale),
        "chains": ledger,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("freeze", "capture", "replay"))
    parser.add_argument("--freeze-sha256")
    parser.add_argument("--source-root", type=Path, default=HERE.parents[2])
    args = parser.parse_args()
    freeze = HERE / "freeze.json"
    plan = load(HERE / "protocol.json")
    payload = {"version": plan["version"], "before_first_service_comparison": True,
               "files_sha256": {p: digest(HERE / p) for p in FROZEN}}
    if args.action == "freeze":
        parent_inputs(plan)
        with freeze.open("xb") as stream:
            stream.write(encoded(payload))
        print(digest(freeze))
        return
    pin = args.freeze_sha256
    require(digest(freeze) == pin and load(freeze) == payload, "external pin and frozen inputs")
    out = HERE / "results"
    if args.action == "capture":
        out.mkdir()
        with (out / "first-attempt.json").open("xb") as stream:
            stream.write(encoded({"freeze_sha256": pin, "exclusive": True}))
    result = encoded(calculate(plan, args.source_root, pin))
    path = out / "study.json"
    if args.action == "capture":
        with path.open("xb") as stream:
            stream.write(result)
    else:
        require(result == path.read_bytes(), "exact matched service replay")
    print(json.dumps({"status": "PASS", "freeze_sha256": pin, "study_sha256": digest(path)}))


if __name__ == "__main__":
    main()
