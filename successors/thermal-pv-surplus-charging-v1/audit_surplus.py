"""Reconstruct the surplus-only service and exact lower-bound witnesses."""

import argparse
from collections import Counter
from fractions import Fraction as Q
from math import lcm

from run_surplus import ARMS, CAPS, admit, arguments, bind, cases, encode, need, recorded, summarize
from audit_native import backwards, literal_profiles


def decoded_steps(quarters, loads, cap, plant, extra_denominators=()):
    loads = tuple(loads)
    scale = lcm(10**6, cap.denominator, plant.charge.denominator, plant.discharge.denominator,
                *extra_denominators, *(q.denominator for q in loads))
    cap_units = int(cap * scale)
    plant_limit = int(plant.charge * scale)
    multiplier = scale // 10**6
    for block, load in zip(quarters, loads, strict=True):
        load_units = int(load * scale)
        for sample in block:
            excess = sample * multiplier - load_units
            if excess > 0:
                yield 81 * min(plant_limit, excess), 0, False, scale
            else:
                missing = max(0, -excess - cap_units)
                yield -100 * missing, missing, -excess >= cap_units, scale


def reserve_proof(quarters, loads, cap, plant, certificate):
    n = sum(map(len, quarters))
    last = n
    kind = certificate["kind"]
    begin = end = 0
    if kind == "stock":
        begin, end = certificate["bins"]
        origin, closing = Q(certificate["origin_kWh"]), Q(certificate["required_kWh"])
        need(0 <= begin < end <= n and origin == (plant.capacity if begin else plant.opening)
             and (closing == 0 or end == n and closing == plant.opening), "attested stock interval")
    steps = decoded_steps((reversed(block) for block in reversed(quarters)), reversed(loads), cap, plant,
                          (plant.opening.denominator, plant.capacity.denominator))
    required = ceiling = unit = 0
    certificate_increment = slope = 0
    power_at_witness = None
    peak = 0
    for delta, missing, left_active, scale in steps:
        if last == n:
            unit = 32400 * scale
            required = int(plant.opening * unit)
            ceiling = int(plant.capacity * unit)
        last -= 1
        required = max(0, required - delta)
        need(required <= ceiling, "backward reserve within capacity")
        peak = max(peak, missing)
        if certificate.get("bin") == last:
            power_at_witness = missing
        if begin <= last < end:
            certificate_increment += delta
            slope += left_active
    need(last == 0 and required <= plant.opening * unit and Q(peak * 32400, unit) <= plant.discharge,
         "power, full service and restored opening stock")
    if kind == "stock":
        need(cap > 0 and slope > 0 and origin + Q(certificate_increment, unit) == closing,
             "strict exact lower bound from a tight stock interval")
    elif kind == "discharge_power":
        need(cap > 0 and power_at_witness == peak and Q(peak * 32400, unit) == plant.discharge,
             "mandatory discharge binds at the certified sample")
    else:
        need(kind == "original_cap" and cap == 0, "nonnegative import cap floor")
    return n


def battery_proof(quarters, loads, cap, plant):
    steps = list(decoded_steps(quarters, loads, cap, plant))
    scale = steps[0][-1]
    peak = Q(max(s[1] for s in steps), scale)
    bounds = backwards([s[0] for s in steps], scale * 32400)
    flags = []
    if peak > plant.discharge:
        flags.append("discharge_power")
    if bounds["unbounded_increment_kWh"] < 0:
        flags.append("terminal_energy")
    opening = max(plant.opening, bounds["opening_floor_kWh"])
    capacity = max(bounds["drawdown_kWh"], opening + bounds["terminal_headroom_kWh"])
    return {"requirements": bounds | {"status": "+".join(flags) if flags else "feasible"},
            "maximum_mandatory_discharge_kW": peak,
            "minimum_design": None if flags else {"opening_kWh": opening, "capacity_kWh": capacity}}


def audit(inputs, previous, marker, saved):
    plant = inputs[0]
    need(all(saved.get(k) == v for k, v in marker.items()) and saved["source_counts"] == previous["source_counts"],
         "frozen study identity and source census")
    certificates = Counter()
    failures = Counter()
    steps = caps = batteries = 0
    for (dates, tag, quarters, paths, old), row in zip(cases(inputs, previous, literal_profiles), saved["rows"], strict=True):
        need(row["dates"] == list(dates) and row["forcing"] == tag
             and row["battery_sizing_caps_kW"] == old["battery_sizing_caps_kW"] and set(row["arms"]) == set(ARMS),
             "exact inherited comparison roles")
        for arm, values in row["arms"].items():
            grid = values["surplus_only"]
            cap, previous_cap = Q(grid["minimum_cap_kW"]), Q(values["grid_assisted_cap_kW"])
            need(cap >= previous_cap == Q(old["arms"][arm]["grid"]["minimum_cap_kW"]), "matched grid-assisted cap")
            certificate = grid["lower_certificate"]
            steps += reserve_proof(quarters, paths[arm], cap, plant, certificate)
            certificates[certificate["kind"]] += 1
            caps += 1
            for mode in CAPS:
                compared = values["battery"][mode]
                fixed = Q(old["battery_sizing_caps_kW"][mode])
                expected = battery_proof(quarters, paths[arm], fixed, plant)
                prior = old["arms"][arm]["battery"][mode]["minimum_design"]["capacity_kWh"]
                need(encode(expected | {"parent_capacity_kWh": prior}) == encode(compared),
                     "independently reproduced sizing or failure")
                failures[expected["requirements"]["status"]] += 1
                batteries += 1
    need(caps == 675 and batteries == 1350 and steps == caps * 17280
         and encode(summarize(saved["rows"], inputs[-1], plant)) == encode(saved["summary"]),
         "full paired study and exact summaries")
    return {"status": "PASS", **saved["source_counts"], "grid_caps_checked": caps, "battery_cases_checked": batteries,
            "grid_reserve_bins": steps, "battery_reserve_bins": batteries * 17280,
            "grid_certificates": dict(certificates), "fixed_cap_status_counts": dict(failures)}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    arguments(cli)
    cli.add_argument("--freeze-sha256", required=True)
    cli.add_argument("--study-sha256", required=True)
    args = cli.parse_args()
    (inputs, previous), freeze = bind(args.thermal_root, args.solar_root)
    marker = admit(freeze, args.freeze_sha256)
    result = audit(inputs, previous, marker, recorded(marker, args.study_sha256))
    print(encode(result | {"study_sha256": args.study_sha256}).decode(), end="")


if __name__ == "__main__":
    main()
