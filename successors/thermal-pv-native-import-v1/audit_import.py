"""Independently verify feasible reserves and exact lower certificates."""

import argparse
from collections import Counter
from fractions import Fraction as Q
from math import lcm

from run_import import CAPS, admit, arguments, bind, census, encode, need, recorded, summary
from audit_native import literal_profiles


def verify_path(quarters, loads, plant, opening, capacity, cap, original, certificate):
    slacks = [cap - load for load in loads]
    scale = lcm(10**6, plant.charge.denominator, plant.discharge.denominator,
                opening.denominator, capacity.denominator, *(s.denominator for s in slacks))
    unit = scale * 360 * 90
    required = initial = int(opening * unit)
    ceiling = int(capacity * unit)
    dis = int(plant.discharge * scale)
    chg = int(plant.charge * scale)
    stride = scale // 10**6
    least = 0
    n = sum(map(len, quarters))
    pos = n

    kind = certificate["kind"]
    if kind == "stock":
        a, b = certificate["bins"]
        origin, closing = Q(certificate["origin_kWh"]), Q(certificate["required_kWh"])
        need(0 <= a < b <= n and origin == (capacity if a else opening)
             and (closing == 0 or (b == n and closing == opening)), "stock certificate boundaries")
    else:
        a = b = 0
    interval = left_slope = 0
    power_witness = None
    overflow = False
    for block, net in zip(reversed(quarters), reversed(slacks), strict=True):
        base = int(net * scale)
        for pv in reversed(block):
            pos -= 1
            surplus = base + stride * pv
            least = min(least, surplus)
            delta = min(100 * surplus, 81 * surplus, 81 * chg)
            required = max(0, required - delta)
            overflow |= required > ceiling
            if a <= pos < b:
                interval += delta
                left_slope += 100 if surplus <= 0 else 81 if surplus <= chg else 0
            if pos == certificate.get("bin"):
                power_witness = surplus
    need(pos == 0 and not overflow and required <= initial and least >= -dis,
         "full native service and terminal stock by backward reserve")
    if kind == "original_cap":
        need(cap == original, "declared starting cap is attained")
    elif kind == "discharge_power":
        need(cap > original and power_witness == least == -dis, "saturated mandatory discharge lower bound")
    else:
        need(kind == "stock" and cap > original and origin - closing + Q(interval, unit) == 0
             and left_slope > 0, "tight necessary interval with positive left slope")
    return n


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    arguments(cli)
    cli.add_argument("--freeze-sha256", required=True)
    cli.add_argument("--study-sha256", required=True)
    args = cli.parse_args()
    inputs, freeze = bind(args.thermal_root, args.solar_root)
    marker = admit(freeze, args.freeze_sha256)
    result = recorded(marker, args.study_sha256)
    plant, tags, rows, cases = census(inputs, literal_profiles)
    need(result["study"] == marker["study"] and result["freeze_sha256"] == marker["freeze_sha256"]
         and result["source_counts"] == rows, "same study and source census")
    checked = Counter()
    increments = candidates = failures = 0
    for (dates, tag, quarters, loads, designs), row in zip(cases, result["rows"], strict=True):
        need(list(dates) == row["dates"] and tag == row["forcing"] and set(row["designs"]) == set(designs),
             "identical archived comparison roles")
        for name, (prior_cap, design, prior_passes) in designs.items():
            card = row["designs"][name]
            original, opening, capacity, cap, extra = (Q(card[key]) for key in (
                "original_cap_kW", "opening_kWh", "capacity_kWh", "minimum_cap_kW", "extra_cap_kW"))
            need(original == Q(prior_cap) and opening == Q(design["opening_kWh"])
                 and capacity == Q(design["capacity_kWh"]) and 0 <= opening <= capacity
                 and extra == cap - original >= 0 and (prior_passes is None or (extra == 0) == prior_passes),
                 "fixed battery and cap, and inherited native feasibility")
            cert = card["lower_certificate"]
            increments += verify_path(quarters, loads, plant, opening, capacity, cap, original, cert)
            checked[cert["kind"]] += 1
            candidates += 1
            failures += name in CAPS and extra > 0
    need(candidates == 675 and failures == 102 and encode(summary(result["rows"], tags)) == encode(result["summary"]),
         "full prior and common cohort plus case summaries")
    print(encode({"status": "PASS", "study_sha256": args.study_sha256, **rows,
                  "exact_feasible_designs_and_lower_bounds": candidates, "increments_checked": increments,
                  "lower_certificates": dict(checked), "inherited_individual_failures_reconciled": failures}).decode(), end="")


if __name__ == "__main__":
    main()
