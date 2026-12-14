"""Independently calculate the minimum paid energy by a backward value function."""

from fractions import Fraction as Q
from math import lcm

from run_budget import ARMS, CAPS, admit, bind, cases, cli, encode, need, recorded, summarize
from audit_native import literal_profiles


def backward_slot(reserve, hinge, constant, free_delta, paid_headroom, capacity):
    """Before this slot value is constant + max(0, hinge - stock)."""
    raw = hinge - free_delta
    reserve = max(0, reserve - free_delta - paid_headroom)
    hinge = max(0, min(raw, capacity))
    if reserve > hinge:
        raise ValueError("no feasible stock before this slot")
    return reserve, hinge, constant + max(0, raw - capacity)


def scalar_value(quarters, loads, cap, plant):
    scale = lcm(10**6, cap.denominator, plant.charge.denominator, plant.discharge.denominator,
                plant.capacity.denominator, plant.opening.denominator, plant.closing.denominator,
                *(n.denominator for n in loads))
    cap_units = int(cap * scale)
    unit = scale * 360 * 90
    convert = scale // 10**6
    opening, closing, capacity = (int(x * unit) for x in (plant.opening, plant.closing, plant.capacity))
    charge_limit, discharge_limit = (int(x * scale) for x in (plant.charge, plant.discharge))
    reserve = hinge = closing
    fixed = direct = 0
    for target, block in zip(reversed(loads), reversed(quarters), strict=True):
        demand = int(target * scale)
        for solar in reversed(block):
            net = demand - solar * convert
            available_grid = cap_units - net
            discharge = max(0, -available_grid)
            if discharge > discharge_limit:
                raise ValueError("power infeasibility in independently decoded path")
            shared_charge = min(charge_limit, max(0, available_grid))
            local = min(charge_limit, -net) if net < 0 else 0
            available_paid = shared_charge - local
            need(available_paid >= 0, "grid has nonnegative share of available charging")
            reserve, hinge, fixed = backward_slot(reserve, hinge, fixed, 81 * local - 100 * discharge,
                                                   81 * available_paid, capacity)
            direct += max(0, min(cap_units, net))
    need(opening >= reserve, "independent backward stock is feasible at opening")
    paid_ac = Q(fixed + max(0, hinge - opening), 29160 * scale)
    direct_ac = Q(direct, 360 * scale)
    return {"cap_kW": cap, "minimum_grid_charge_AC_kWh": paid_ac, "direct_grid_AC_kWh": direct_ac,
            "total_grid_AC_kWh": paid_ac + direct_ac, "minimum_required_opening_kWh": Q(reserve, unit)}


def audit(bound, marker, saved):
    check = 0
    bins = 0
    plant = bound[0][0]
    need(all(saved.get(k) == v for k, v in marker.items()) and saved["source_counts"] == bound[1]["source_counts"],
         "same frozen source cohort and outcome identity")
    for (dates, scenario, quarters, paths, limits), row in zip(cases(bound, literal_profiles), saved["rows"], strict=True):
        need(tuple(row["dates"]) == dates and row["forcing"] == scenario and set(row["arms"]) == set(ARMS), "complete matched roster")
        for arm, caps in limits.items():
            need(set(row["arms"][arm]) == set(CAPS), "complete interpolation arms")
            for key, cap in caps.items():
                result = scalar_value(quarters, paths[arm], cap, plant)
                need(encode(result) == encode(row["arms"][arm][key]), "independent optimum, reserve and AC energy accounting")
                check += 1
                bins += sum(map(len, quarters))
    need(check == 2025 and bins == 2025 * 17280 and encode(summarize(saved["rows"])) == encode(saved["summary"]),
         "exact cohort of grid budget comparisons and summary")
    return {"status": "PASS", "grid_budget_optima": check, "native_value_steps": bins, **saved["source_counts"]}


if __name__ == "__main__":
    args = cli()
    bound, freeze = bind(args.thermal_root, args.solar_root)
    marker = admit(freeze, args.freeze_sha256)
    result = audit(bound, marker, recorded(marker, args.study_sha256))
    print(encode(result | {"study_sha256": args.study_sha256, "freeze_sha256": args.freeze_sha256}).decode(), end="")
