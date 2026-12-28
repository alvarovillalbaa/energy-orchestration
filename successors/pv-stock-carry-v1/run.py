"""Compare exact carried PV inventory under three causal schedules."""

import argparse
from fractions import Fraction
import json
from pathlib import Path
from statistics import median

from inputs import HERE, chains, digest, load, read_days, require
from inventory import ARMS, requirement, setpoints


FROZEN = ("README.md", "protocol.json", "inputs.py", "inventory.py", "run.py")
MODES = ("with_losses", "lossless")


def encoded(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), default=str) + "\n").encode()


def analyze_chain(group):
    powers = list(zip(*(setpoints(w.past) for w in group), strict=True))
    results = {
        policy: {mode: requirement(group, values, mode == "with_losses") for mode in MODES}
        for policy, values in zip(ARMS, powers, strict=True)
    }
    endpoint_difference = Fraction(sum(group[-1].target) - sum(group[0].past), 360_000)
    mean = results["previous_mean"]
    require(mean["lossless"]["terminal_change_Wh"] == endpoint_difference
            and mean["with_losses"]["terminal_change_Wh"] ==
            endpoint_difference - mean["with_losses"]["conversion_loss_Wh"], "telescoping block energy")
    return {"start_second": group[0].second, "stop_second": group[-1].second + 300,
            "windows": len(group), "mean_telescoping_endpoint_difference_Wh": endpoint_difference,
            "results": results}


def summarize(plan, groups, complete):
    summary = {}
    c = plan["capacity_gate_Wh"]
    for arm in ARMS:
        summary[arm] = {}
        for mode in MODES:
            rows = [r["results"][arm][mode] for r in groups]
            days = [r["results"][arm][mode] for r in complete]
            gates = {}
            for p in plan["directional_power_gates_W"]:
                passing = [x for x in days if max(x["charge_W"], x["discharge_W"]) <= p]
                gates[p] = {
                    "gap_free_days_through_power_gate": len(passing),
                    "days_through_power_and_capacity_with_carry": sum(x["capacity_Wh"] <= c for x in passing),
                    "days_through_power_and_capacity_with_window_reset": sum(
                        x["largest_window_reset_capacity_Wh"] <= c for x in passing
                    ),
                }
            summary[arm][mode] = {
                "median_carried_capacity_Wh": median(x["capacity_Wh"] for x in rows),
                "median_largest_window_reset_capacity_Wh": median(x["largest_window_reset_capacity_Wh"] for x in rows),
                "median_within_chain_carry_increase_Wh": median(x["carry_increase_Wh"] for x in rows),
                "maximum_carried_capacity_Wh": max(x["capacity_Wh"] for x in rows),
                "chains_with_strict_carry_increase": sum(x["carry_increase_Wh"] > 0 for x in rows),
                "median_terminal_change_Wh": median(x["terminal_change_Wh"] for x in rows),
                "median_conversion_loss_Wh": median(x["conversion_loss_Wh"] for x in rows),
                "aggregate_scheduled_ac_Wh": sum(x["scheduled_ac_Wh"] for x in rows),
                "maximum_charge_W": max(x["charge_W"] for x in rows),
                "maximum_discharge_W": max(x["discharge_W"] for x in rows),
                "gap_free_day_gates": gates,
            }
    return summary


def calculate(plan, root, pin):
    require((plan["native_seconds"], plan["bins_per_window"]) == (10, 30)
            and Fraction(plan["one_way_efficiency"]) == Fraction(9, 10)
            and Fraction(plan["lossless_ablation_efficiency"]) == 1, "fixed inventory tick arithmetic")
    windows, statuses, _ = read_days(plan, root)
    ledger = []
    for day, rows in windows.items():
        current = [analyze_chain(group) for group in chains(rows)]
        gap_free = len(rows) == 287
        require(not gap_free or len(current) == 1, "full day is one chain")
        ledger.append({"day": day, "gap_free_scored_day": gap_free,
                       "source_dispositions": statuses[day], "chains": current})
    groups = [group for day in ledger for group in day["chains"]]
    complete = [day["chains"][0] for day in ledger if day["gap_free_scored_day"]]
    summary = summarize(plan, groups, complete)
    baseline, corrected = (summary[arm]["with_losses"] for arm in ("previous_mean", "loss_balanced"))
    power_gate = max(plan["directional_power_gates_W"])
    baseline_days, corrected_days = (
        record["gap_free_day_gates"][power_gate]["days_through_power_and_capacity_with_carry"]
        for record in (baseline, corrected)
    )
    primary = (
        corrected["median_carried_capacity_Wh"] < baseline["median_carried_capacity_Wh"]
        and corrected_days >= baseline_days
    )
    return {
        "version": plan["version"], "freeze_sha256": pin,
        "inputs_sha256": {name: plan[name + "_sha256"] for name in ("producer_result", "projection", "parent_result")},
        "counts": {"calendar_days": len(ledger), "gap_free_days": len(complete), "chains": len(groups),
                   "complete_windows": sum(x["windows"] for x in groups),
                   "inventory_certificates": len(groups) * len(ARMS) * len(MODES)},
        "primary_efficiency_balanced_meets_both_criteria": primary, "summary": summary, "days": ledger,
    }


def freeze_payload(plan):
    return {"version": plan["version"], "before_first_carried_inventory_comparison": True,
            "files_sha256": {name: digest(HERE / name) for name in FROZEN}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("freeze", "capture", "replay"))
    parser.add_argument("--freeze-sha256")
    parser.add_argument("--source-root", type=Path, default=HERE.parents[2])
    args = parser.parse_args()
    plan = load(HERE / "protocol.json")
    freeze = HERE / "freeze.json"
    if args.action == "freeze":
        with freeze.open("xb") as stream:
            stream.write(encoded(freeze_payload(plan)))
        print(digest(freeze))
        return
    pin = args.freeze_sha256
    require(digest(freeze) == pin and load(freeze) == freeze_payload(plan), "external pin and frozen study")
    out = HERE / "results"
    if args.action == "capture":
        out.mkdir()
        with (out / "first-attempt.json").open("xb") as stream:
            stream.write(encoded({"freeze_sha256": pin, "exclusive": True}))
    payload = encoded(calculate(plan, args.source_root, pin))
    dest = out / "study.json"
    if args.action == "capture":
        with dest.open("xb") as stream:
            stream.write(payload)
    else:
        require(payload == dest.read_bytes(), "exact carried inventory replay")
    print(json.dumps({"status": "PASS", "freeze_sha256": pin, "study_sha256": digest(dest)}))


if __name__ == "__main__":
    main()
