"""Capture or byte-verify the registered study and independent certificates."""

import argparse
from collections import Counter
from fractions import Fraction as Q
import json

from audit import verify_dispatch, verify_optimum
from inputs import HERE, WORKSPACE, check_pins, digest, encoded, load, paired_days, require
from model import battery_step, dispatch, metrics, optimum

PEAK = "daily_peak_kW"
COMPARISONS = {
    "shift_vs_recorded": ("recorded", "shift"),
    "battery_vs_recorded": ("recorded", "battery"),
    "shift_battery_vs_recorded": ("recorded", "shift_battery"),
    "shift_battery_vs_battery": ("battery", "shift_battery"),
}


def reductions(values):
    return {
        "lower": sum(value > 0 for value in values),
        "same": sum(value == 0 for value in values),
        "higher": sum(value < 0 for value in values),
        "mean_reduction": sum(values) / len(values),
    }


def summarize(rows):
    arms = [row["arms"] for row in rows]
    fields = (PEAK, "event_peak_kW", "post_event_peak_kW", "import_kWh")
    comparisons = {
        label: {metric: reductions([item[base][metric] - item[other][metric] for item in arms])
                for metric in fields}
        for label, (base, other) in COMPARISONS.items()
    }
    interaction = [row["interaction_kW"] for row in rows]
    bounds = [row["conditional_optima"] for row in rows]
    return {
        "comparisons": comparisons,
        "interaction_kW": {
            "positive": sum(value > 0 for value in interaction),
            "zero": sum(value == 0 for value in interaction),
            "negative": sum(value < 0 for value in interaction),
            "mean": sum(interaction) / len(interaction),
            "min": min(interaction),
            "max": max(interaction),
        },
        "shifted_vs_recorded_conditional_optimum_kW": reductions([
            item["recorded"]["peak_kW"] - item["shift"]["peak_kW"] for item in bounds]),
        "causal_policy_mean_gap_to_conditional_optimum_kW": {
            battery: sum(arm[battery][PEAK] - bound[ev]["peak_kW"]
                         for arm, bound in zip(arms, bounds, strict=True)) / len(rows)
            for ev, battery in (("recorded", "battery"), ("shift", "shift_battery"))
        },
        "totals": {
            arm: {key: sum(item[arm][key] for item in arms)
                  for key in ("import_kWh", "charged_kWh", "discharged_kWh",
                              "conversion_loss_kWh", "terminal_stock_kWh")}
            for arm in arms[0]
        },
    }


def evaluate(days, event, physical, fraction):
    step = battery_step()
    counts = Counter()
    certificates = Counter()
    for row in days:
        if row["status"] not in ("analyzed", "no_charge"):
            continue
        raw = row["recorded_net"]
        shifted = [load + new - old for load, new, old in zip(
            raw, row["shifted_ev"], row["recorded_ev"], strict=True)]
        arms, actions, bounds = {}, {}, {}
        for ev, battery, net in (("recorded", "battery", raw), ("shift", "shift_battery", shifted)):
            action = dispatch(net, *physical, fraction, step)
            arms[ev], arms[battery] = metrics(net, event), metrics(net, event, action)
            actions[battery] = action
            bounds[ev] = optimum(net, *physical)
            verify_dispatch(net, action, arms[battery], event, *physical, fraction)
            verify_optimum(net, bounds[ev], arms[battery][PEAK], *physical)
            counts["checked_dispatch_hours"] += len(net)
            certificates[bounds[ev]["certificate"]["kind"]] += 1
        if row["status"] == "no_charge":
            require(arms["battery"] == arms["shift_battery"] and arms["recorded"] == arms["shift"]
                    and actions["battery"] == actions["shift_battery"]
                    and bounds["recorded"] == bounds["shift"], "matched no-charge control")
            counts["matched_no_charge_controls"] += 1
        interaction = arms["battery"][PEAK] + arms["shift"][PEAK] - arms["recorded"][PEAK]
        row.update(arms=arms, battery_actions=actions, conditional_optima=bounds,
                   interaction_kW=interaction - arms["shift_battery"][PEAK])
    return {"checks": dict(counts), "binding_certificates": dict(certificates)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("capture", "replay"))
    parser.add_argument("--freeze-sha256", required=True)
    args = parser.parse_args()
    protocol = load(HERE / "protocol.json")
    manifest_path = HERE / "freeze.json"
    pin = args.freeze_sha256
    require(digest(manifest_path) == pin, "external freeze identity")
    manifest = load(manifest_path)
    require(manifest["version"] == protocol["version"] and manifest["before_first_calculation"],
            "registered study")
    check_pins(HERE, manifest["files_sha256"])
    check_pins(WORKSPACE, protocol["input_sha256"])
    out = HERE / "results"
    capture = args.mode == "capture"

    def retain(name, value):
        path = out / f"{name}.json"
        payload = encoded(value)
        if capture:
            with path.open("xb") as stream:
                stream.write(payload)
        else:
            require(path.read_bytes() == payload, f"identical scientific bytes for {name}")

    if capture:
        out.mkdir()
    retain("first-attempt", {"exclusive": True, "freeze_sha256": pin})
    days, dispositions, sessions, tape = paired_days(protocol)
    physical = tuple(Q(protocol[key]) for key in ("capacity_kWh", "bus_rate_kW", "one_way_efficiency"))
    audit = evaluate(days, protocol["event_hours_utc"], physical, Q(protocol["running_target_fraction"]))
    records = [row for row in days if row["status"] == "analyzed"]
    counts = {"calendar_days": len(days), "sessions": sessions, **dispositions}
    common = {"status": "PASS", "version": protocol["version"], "freeze_sha256": pin,
              "counts": counts, "hour_tape_sha256": tape}
    retain("study", {**common, "days": days, "charging_day_summary": summarize(records)})
    retain("audit", {**common, **audit, "independently_reconstructed_ev_slots": 24 * len(records)})
    print(json.dumps({**common, **audit, "scientific_sha256": {
        name: digest(out / f"{name}.json") for name in ("study", "audit")}}))


if __name__ == "__main__":
    main()
