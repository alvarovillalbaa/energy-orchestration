"""Rebuild the solar tape and independently certify caps and causal actions."""

from fractions import Fraction as Q
from math import lcm

from audit_total_import import literal_profiles, literal_value
from run_no_preview import ARMS, CAPS, encode, need, parent, summarize


def verify_cap(loads, plant, proof):
    cap = Q(proof["with_battery_kW"])
    need(cap >= 0 and Q(proof["without_battery_kW"]) == max(0, *loads)
         and all(p-cap <= plant.discharge for p in loads), "no-solar power test")
    increments = []
    stock = plant.opening
    for load in loads:
        surplus = min(plant.charge, cap-load)
        delta = (surplus*plant.eta_charge if surplus >= 0 else surplus/plant.eta_discharge)*plant.hours
        increments.append(delta)
        stock = min(plant.capacity, stock+delta)
        need(stock >= 0, "no-solar witness stays nonnegative at every quarter")
    need(stock >= plant.closing, "no-solar witness restores the terminal floor")
    cut = proof["lower_certificate"]
    kind = cut["kind"]
    if kind == "zero_import":
        need(cap == 0, "nonnegative grid cap floor")
    elif kind == "discharge_power":
        need(loads[cut["slot"]]-plant.discharge == cap, "power cut is sharp")
    else:
        a, b = cut["interval"]
        origin = plant.opening if a == 0 else plant.capacity
        goal = plant.closing if b == len(loads) else Q(0)
        need(0 <= a < b <= len(loads) and kind == ("terminal_stock" if b == len(loads) else "internal_stock")
             and Q(cut["origin_kWh"]) == origin and Q(cut["required_kWh"]) == goal
             and origin+sum(increments[a:b]) == goal and any(cap-n <= plant.charge for n in loads[a:b]),
             "exact stock cut excludes every smaller cap")
    return cap, increments


def literal_actions(quarters, loads, increments, cap, plant):
    scale = lcm(10**6, cap.denominator, plant.charge.denominator, plant.discharge.denominator,
                plant.opening.denominator, plant.closing.denominator, plant.capacity.denominator,
                *(n.denominator for n in loads))
    quantum = 32400*scale
    opening, r, top = (int(value*quantum) for value in (plant.opening, plant.closing, plant.capacity))
    grid, p_chg, p_dis = (int(value*scale) for value in (cap, plant.charge, plant.discharge))
    width = len(quarters[0])
    reserve = []
    for shift in reversed(increments):
        delta = shift*quantum/width
        need(delta.denominator == 1, "same exact ten-second reserve units")
        step = int(delta)
        for _ in range(width):
            reserve.append(r)
            r = max(0, r-step)
    need(r <= opening, "literal opening admits the zero-solar reserve")
    total, direct, bought, local, discharged, peak, slack = 0, 0, 0, 0, 0, 0, opening-r
    stock = opening
    for load, block in zip(loads, quarters, strict=True):
        fixed = int(load*scale)
        for pv in block:
            need(pv >= 0, "nonnegative measured PV support")
            next_reserve = reserve.pop()
            net = fixed-pv*(scale//10**6)
            remaining_load = max(0, net)
            base_grid = min(grid, remaining_load)
            compulsory = remaining_load-base_grid
            available_local = min(p_chg, max(0, -net))
            free_store = min(top-stock, 81*available_local)
            base = stock+free_store-100*compulsory
            lower_reachable = base-100*(min(p_dis, remaining_load)-compulsory)
            upper_reachable = min(top, base+81*min(p_chg-available_local, grid-base_grid))
            end = max(next_reserve, lower_reachable)
            need(0 <= compulsory <= p_dis and 0 <= next_reserve <= end <= upper_reachable <= top,
                 "independent reachable stock interval")
            paid = max(0, end-base)
            extra_delivered = max(0, base-end)
            from_grid = 8100*base_grid-81*extra_delivered
            draw = from_grid+100*paid
            need(0 <= from_grid <= draw <= 8100*grid, "literal current-bin AC service")
            total += draw
            direct += from_grid
            bought += 100*paid
            local += 100*free_store
            discharged += 81*(100*compulsory+extra_delivered)
            stock = end
            peak = max(peak, draw)
            slack = min(slack, end-next_reserve)
    need(not reserve, "full ten-second path")
    unit = 2916000*scale
    return {"import_AC_kWh": Q(total, unit), "grid_charge_AC_kWh": Q(bought, unit),
            "local_charge_AC_kWh": Q(local, unit), "direct_import_AC_kWh": Q(direct, unit),
            "discharge_AC_kWh": Q(discharged, unit), "closing_kWh": Q(stock, quantum),
            "minimum_reserve_slack_kWh": Q(slack, quantum), "required_opening_kWh": Q(r, quantum),
            "peak_import_kW": Q(peak, 8100*scale)}


def audit(plan, context, old, marker, saved):
    plant = context[1][0][0]
    need(all(saved[k] == v for k, v in marker.items()) and saved["source_counts"] == old["source_counts"],
         "same measured and authored lineage")
    paths = steps = 0
    for (days, tag, quarters, loads, limits, _), row in zip(parent.paths(context, literal_profiles), saved["rows"], strict=True):
        need(list(days) == row["dates"] and tag == row["forcing"] and row["arms"].keys() == set(ARMS)
             and all(len(q) == plan["steps_per_quarter"] for q in quarters), "same complete paired cohort")
        for name, card in row["arms"].items():
            path = loads[name]
            cap, delta = verify_cap(path, plant, card["no_solar"])
            need(set(card["inherited_caps_kW"]) == set(CAPS) and
                 {k: Q(v) for k, v in card["inherited_caps_kW"].items()} == limits[name] and
                 cap >= limits[name][CAPS[0]], "same inherited cap comparison")
            actual = literal_actions(quarters, path, delta, cap, plant)
            need(encode(actual) == encode(card["causal"]), "same current-only energy, stock and peak")
            optimum, initial, surplus, load = literal_value(quarters, path, cap, plant)
            ideal = {k: Q(v) for k, v in card["perfect_preview"].items()}
            paid, local, direct, end = (ideal[k] for k in ("attaining_grid_charge_AC_kWh", "attaining_local_charge_AC_kWh",
                                                          "attaining_direct_import_AC_kWh", "closing_kWh"))
            discharge = ideal["total_discharge_AC_kWh"]
            need(ideal["cap_kW"] == cap and ideal["minimum_total_import_AC_kWh"] == optimum == paid+direct
                 and ideal["minimum_required_opening_kWh"] == initial and load == direct+discharge
                 and surplus == local+ideal["curtailed_local_AC_kWh"] and
                 end == plant.opening+plant.eta_charge*(paid+local)-discharge/plant.eta_discharge
                 and plant.closing <= end <= plant.capacity and all(x >= 0 for x in ideal.values()), "exact matched oracle")
            gap = actual["import_AC_kWh"]-optimum
            diff = (actual["grid_charge_AC_kWh"]-paid, actual["local_charge_AC_kWh"]-local, actual["closing_kWh"]-end)
            saved_diff = [Q(card["comparison"][k]) for k in ("extra_grid_charge_AC_kWh", "extra_local_charge_AC_kWh",
                                                            "extra_terminal_stock_kWh")]
            need(gap == Q(card["comparison"]["import_premium_AC_kWh"]) >= 0 and tuple(saved_diff) == diff
                 and sum(v*w for v, w in zip(diff, (Q(19,100), Q(-81,100), Q(9,10)), strict=True)) == gap,
                 "exactly attributed import premium")
            paths += 1
            steps += sum(map(len, quarters))
    need(paths == plan["site_paths"] and steps == paths*plan["slots_per_path"]
         and encode(summarize(saved["rows"])) == encode(saved["summary"]), "complete certified cohort and summary")
    return {"status": "PASS", "certified_no_solar_caps": paths, "independent_current_only_slots": steps,
            "independent_perfect_preview_optima": paths, **saved["source_counts"]}
