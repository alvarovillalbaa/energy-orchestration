"""Check the site designs with reverse stock propagation and a second PV reader."""

import argparse
from collections import Counter
from fractions import Fraction as Q

from run_transfer import (
    ARMS, CAPS, admit, arguments, bind, census, encode, need, prefix_certificate, recorded, summarize,
)
from audit_import import verify_path
from audit_native import backward_native, literal_profiles


def battery_from_reserve(quarters, loads, cap, plant):
    peak, _, bounds = backward_native(quarters, loads, cap, plant)
    if peak > plant.discharge:
        return {"requirements": bounds | {"status": "discharge_power"}, "minimum_design": None}
    if bounds["unbounded_increment_kWh"] < 0:
        return {"requirements": bounds | {"status": "terminal_energy"}, "minimum_design": None}
    opening = max(plant.opening, bounds["opening_floor_kWh"])
    capacity = max(bounds["drawdown_kWh"], opening + bounds["terminal_headroom_kWh"])
    return {"requirements": bounds | {"status": "feasible"},
            "minimum_design": {"opening_kWh": opening, "capacity_kWh": capacity}}


def audit(inputs, marker, saved):
    plant, _, _, _, earlier, loads = inputs
    need(all(saved.get(k) == v for k, v in marker.items()) and saved["source_counts"] == earlier["source_counts"],
         "pinned identity and complete sample census")
    caps = batteries = steps = 0
    kinds = Counter()
    prefix = Counter()
    for (dates, tag, quarters, paths, old), row in zip(census(inputs, literal_profiles), saved["rows"], strict=True):
        expected_caps = {mode: old[mode]["cap_kW"] for mode in CAPS}
        need(list(dates) == row["dates"] and tag == row["forcing"]
             and expected_caps == row["battery_sizing_caps_kW"] and set(row["arms"]) == set(ARMS),
             "exact archived caps and treatment roles")
        for arm in ARMS:
            design = row["arms"][arm]
            card = design["grid"]
            certificate = card["lower_certificate"]
            steps += verify_path(quarters, paths[arm], plant, plant.opening, plant.capacity,
                                 Q(card["minimum_cap_kW"]), Q(0), certificate)
            kinds[certificate["kind"]] += 1
            prefix[arm] += prefix_certificate(certificate)
            caps += 1
            for mode, limit in expected_caps.items():
                result = battery_from_reserve(quarters, paths[arm], Q(limit), plant)
                need(encode(result) == encode(design["battery"][mode]), "same exact battery bounds and minimum")
                batteries += 1
    need(caps == 675 and batteries == 1350 and steps == caps * 17280
         and encode(summarize(saved["rows"], loads, plant)) == encode(saved["summary"]),
         "complete independent checks and aligned summaries")
    return {"status": "PASS", **saved["source_counts"], "minimum_grid_caps_checked": caps,
            "minimum_battery_designs_checked": batteries, "grid_reserve_steps_checked": steps,
            "battery_reserve_steps_checked": batteries * 17280, "grid_lower_certificates": dict(kinds),
            "unchanged_prefix_certificates": dict(prefix)}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    arguments(cli)
    cli.add_argument("--freeze-sha256", required=True)
    cli.add_argument("--study-sha256", required=True)
    args = cli.parse_args()
    inputs, freeze = bind(args.thermal_root, args.solar_root)
    marker = admit(freeze, args.freeze_sha256)
    saved = recorded(marker, args.study_sha256)
    result = audit(inputs, marker, saved)
    print(encode(result | {"study_sha256": args.study_sha256}).decode(), end="")


if __name__ == "__main__":
    main()
