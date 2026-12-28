"""Verify the minimum import by a scalar continuation at full stock."""

from fractions import Fraction as Q
from math import lcm
import sys

from run_total_import import ARMS, CAPS, admission, bind, cli, encode, need, paths, recorded, summarize
from audit_native import literal_profiles


def step_at_capacity(r, a, b, full, f, u, d, direct, capacity):
    free = min(capacity, capacity + f)
    if free < r:
        # This branch is possible only when the paid headroom meets the deficit.
        charge, discharge, after = r - free, 0, r
    else:
        charge, discharge = 0, max(0, min(d, free-b))
        after = free-discharge
    need(charge <= u, "full stock has a feasible next action")
    top = full + 19*max(0, a-after) + 81*max(0, b-after) + direct + 100*charge - 81*discharge
    return max(0, r-f-u), max(0, min(a-f, capacity)), max(0, min(b+d-f, capacity)), top


def literal_value(quarters, loads, cap, plant):
    scale = lcm(10**6, cap.denominator, plant.charge.denominator, plant.discharge.denominator,
                plant.capacity.denominator, plant.opening.denominator, plant.closing.denominator,
                *(n.denominator for n in loads))
    grid = int(cap*scale)
    solar_to_net = scale // 10**6
    charge_limit, discharge_limit = (int(value*scale) for value in (plant.charge, plant.discharge))
    unit = 32400*scale
    opening, r, capacity = (int(value*unit) for value in (plant.opening, plant.closing, plant.capacity))
    high = low = r
    full = surplus = demand = 0
    for load, block in zip(reversed(loads), reversed(quarters), strict=True):
        fixed_load = int(load * scale)
        for solar in reversed(block):
            net = fixed_load - solar*solar_to_net
            green = min(charge_limit, max(0, -net))
            draw = max(0, min(grid, net))
            required = max(0, net-grid)
            need(required <= discharge_limit, "physical mandatory discharge")
            remaining_discharge = min(max(0, net), discharge_limit) - required
            purchase = min(grid-draw, charge_limit-green)
            r, high, low, full = step_at_capacity(r, high, low, full, 81*green -100*required,
                                                  81*purchase, 100*remaining_discharge, 8100*draw, capacity)
            need(0 <= r <= high <= low <= capacity, "ordered marginal and feasible reserve")
            surplus += max(0, -net)
            demand += max(0, net)
    need(opening >= r, "registered opening is feasible")
    best = full + 19*max(0, high-opening) + 81*max(0, low-opening)
    return Q(best, 2916000*scale), Q(r, unit), Q(surplus, 360*scale), Q(demand, 360*scale)


def audit(context, marker, saved):
    plan, bound, archived = context
    plant = bound[0][0]
    need(saved["status"] == "PASS" and
         all(saved[k] == v for k, v in marker.items()) and saved["source_counts"] == archived["source_counts"],
         "same lineage and capture")
    roles = steps = 0
    for (dates, tag, quarters, loads, limits, old), row in zip(paths(context, literal_profiles), saved["rows"], strict=True):
        need(list(dates) == row["dates"] and tag == row["forcing"] and set(row["arms"]) == set(ARMS),
             "all native thermal roles in original order")
        for name, grid in limits.items():
            earlier_cost = None
            need(row["arms"][name].keys() == grid.keys(), "complete cap roles")
            for label, cap in grid.items():
                best, reserve, surplus, load = literal_value(quarters, loads[name], cap, plant)
                values = {k: Q(v) for k,v in row["arms"][name][label].items()}
                paid = values["attaining_grid_charge_AC_kWh"]
                direct = values["attaining_direct_import_AC_kWh"]
                local = values["attaining_local_charge_AC_kWh"]
                discharge = values["total_discharge_AC_kWh"]
                end = values["closing_kWh"]
                need(all(x >= 0 for x in values.values()) and values["cap_kW"] == cap and
                     values["minimum_total_import_AC_kWh"] == best == paid+direct and
                     values["minimum_required_opening_kWh"] == reserve and
                     discharge + direct == load and local + values["curtailed_local_AC_kWh"] == surplus and
                     values["optional_discharge_AC_kWh"] <= discharge and plant.closing <= end <= plant.capacity and
                     plant.opening + plant.eta_charge*(paid+local) - discharge/plant.eta_discharge == end,
                     "independent optimum, physical AC identities and stock closure")
                need((earlier_cost is None or earlier_cost >= best) and best <= Q(old[name][label]["total_grid_AC_kWh"])
                     and paid >= Q(old[name][label]["minimum_grid_charge_AC_kWh"]),
                     "same cap monotonicity and comparison to grid-first")
                earlier_cost = best
                roles += 1
                steps += sum(map(len, quarters))
    need(roles == len(CAPS)*plan["site_paths"] and steps == roles*17280 and
         encode(summarize(saved["rows"], archived["rows"])) == encode(saved["summary"]),
         "complete cohort and exact reported summary")
    return {"status": "PASS", "independent_grid_optima": roles, "ten_second_slots": steps, **saved["source_counts"]}


if __name__ == "__main__":
    args = cli()
    context, freeze = bind(args.thermal_root, args.solar_root)
    marker = admission(freeze, args.freeze_sha256)
    result = audit(context, marker, recorded(marker, args.study_sha256))
    sys.stdout.buffer.write(encode(result | {"freeze_sha256": args.freeze_sha256, "study_sha256": args.study_sha256}))
