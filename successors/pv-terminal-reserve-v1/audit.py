"""Rebuild terminal feasibility from required stock in reverse time."""

from datetime import date, timedelta
from fractions import Fraction as Q
from functools import cache
import json

from run import HERE, bind, digest, load, require


def required_opening(tape, level, fraction_scale, gate, capacity, efficiency, terminal):
    threshold = terminal
    for generation, base, bins in reversed(tape):
        if bins != 1:
            raise ValueError("native ten-second audit required")
        demand = base * level
        recorded = generation * fraction_scale
        if demand > recorded:
            outflow = demand - recorded
            if outflow > gate:
                return None
            threshold += outflow * efficiency.denominator
            if threshold > capacity:
                return None
        else:
            refill = min(gate, recorded - demand) * efficiency.numerator
            threshold = max(0, threshold - refill)
    return threshold


def independent_summary(rows, name):
    selected = [r["arms"][name] for r in rows]
    e = [r["energy_Wh"] for r in selected]
    def total(key):
        return sum(Q(item[key]) for item in e)
    return {"days": len(e), "full_service": sum(Q(item["unmet"]) == 0 for item in e),
            "full_service_and_reserve": sum(item["full_service_and_reserve"] for item in selected),
            "reserve_violations": sum(Q(item["reserve_shortfall_Wh"]) > 0 for item in selected),
            "full_service_and_restored_opening": sum(r["served_and_replenished"] for r in selected),
            "mean_closing_Wh": str(total("closing") / len(e)),
            "delivered_Wh": str(total("requested") - total("unmet")), "scheduled_Wh": str(total("requested")),
            "unmet_Wh": str(total("unmet")), "curtailed_AC_Wh": str(total("curtailed_AC")),
            "reserve_shortfall_Wh": str(sum(Q(r["reserve_shortfall_Wh"]) for r in selected)),
            "inventory_at_gap_Wh": str(sum(Q(r["inventory_at_gap_Wh"]) for r in selected))}


def ledger(tape, record, opening, limit, capacity, scale, eta, unit):
    stock = opening
    request = direct = withdrawn = charged = unmet = curtailed = 0
    for generation, base, _ in tape:
        available = generation * scale
        target = base * record["committed_basis_points"]
        matched = min(available, target)
        deficit, surplus = target - matched, available - matched
        request += target * eta.denominator
        direct += matched * eta.denominator
        discharge = min(stock, min(deficit, limit) * eta.denominator)
        charge = min(capacity - stock, min(surplus, limit) * eta.numerator)
        stock += charge - discharge
        require(0 <= stock <= capacity and (not charge or not discharge), "independent bounded stock")
        withdrawn += discharge
        charged += charge
        unmet += deficit * eta.denominator - discharge
        curtailed += surplus * eta.numerator - charge
    expected = {"requested": Q(request, unit), "direct": Q(direct, unit), "stock_service": Q(withdrawn, unit),
                "charged": Q(charged, unit), "unmet": Q(unmet, unit), "closing": Q(stock, unit),
                "curtailed_AC": Q(curtailed * eta.denominator, eta.numerator * unit)}
    require(expected == {k: Q(v) for k, v in record["energy_Wh"].items()}
            and stock == opening + charged - withdrawn
            and record["served_and_replenished"] == (unmet == 0 and stock >= opening)
            and record["full_service_and_exact_closure"] == (unmet == 0 and stock == opening),
            "independent exact ten-second energy accounting")
    return stock


def check_rate(rate, cases, inputs, original, inherited, report):
    eta = Q(inherited["round_trip_efficiency"])
    scale, span = inherited["fraction_scale"], inherited["native_seconds"]
    gate = int(rate) * 1000 * (inherited["target_seconds"] // span) * scale
    unit = gate // int(rate) * (3600 // span) * eta.denominator
    capacity = int(Q(inherited["usable_stock_Wh"]) * unit)
    stride = original["commitment_stride_basis_points"]
    ratio = Q(original["historical_support_fraction"])
    brackets = slots = 0

    @cache
    def need(day, level, goal):
        return required_opening(inputs[day], level, scale, gate, capacity, eta, goal)

    def feasible(day, level, opening, terminal):
        smallest = need(day, level, terminal)
        return smallest is not None and opening >= smallest

    for label, case in cases.items():
        floor = int(Q(label) * capacity)
        require(Q(case["reserve_Wh"]) * unit == floor, "fixed reserve unit check")
        rows = case["rows"]
        require([r["date"] for r in rows] == report["evaluation_dates"], "unaltered evaluation roster")
        prior, actual = date.min, {"restore_opening": 0, "reserve_only": 0}
        recent = list(report["june_dates"])
        for row in rows:
            day = row["date"]
            stamp = date.fromisoformat(day)
            adjacent = stamp - prior == timedelta(days=1)
            require(adjacent == row["continuous_from_previous_day"], "exact gap continuity")
            historical = recent[-original["recent_complete_days"]:]
            for name, record in row["arms"].items():
                previous_stock = actual[name]
                opening = previous_stock if adjacent else 0
                terminal = max(opening, floor) if name == "restore_opening" else floor
                require(Q(record["opening_Wh"]) * unit == opening and Q(record["selector_terminal_Wh"]) * unit == terminal
                        and record["training_dates"] == historical and max(historical) < day
                        and Q(record["inventory_at_gap_Wh"]) * unit == (0 if adjacent else previous_stock),
                        "actual opening, exact terminal target and completed training history")
                level = record["committed_basis_points"]
                supported = sum(feasible(d, level, opening, terminal) for d in historical)
                target = record["required_historical_support"]
                require(target - 1 < len(historical) * ratio <= target and supported == record["supported_days"]
                        and record["supported_commitment"] == (supported >= target)
                        and (supported >= target or level == 0), "historical commitment support and fallback")
                new_support = None if level == scale else sum(feasible(d, level + stride, opening, terminal) for d in historical)
                require(new_support == record["next_supported_days"] and (new_support is None or new_support < target),
                        "next commitment exceeds historical support")
                for key, reserve in (("same_opening_reserve_maximum_basis_points", floor),
                                     ("same_opening_restore_maximum_basis_points", max(opening, floor))):
                    maximum = record[key]
                    if maximum is None:
                        require(not feasible(day, 0, opening, reserve), "reserve infeasible even without delivery")
                    else:
                        require(feasible(day, maximum, opening, reserve) and
                                (maximum == scale or not feasible(day, maximum + stride, opening, reserve)),
                                "same-opening optimum and next step refusal")
                ending = ledger(inputs[day], record, opening, gate, capacity, scale, eta, unit)
                actual[name] = ending
                passes = Q(record["energy_Wh"]["unmet"]) == 0 and ending >= floor
                require(record["full_service_and_reserve"] == passes == feasible(day, level, opening, floor)
                        and Q(record["reserve_shortfall_Wh"]) * unit == max(0, floor - ending), "measured tape service and reserve")
                slots += len(inputs[day])
                brackets += 1
            recent.append(day)
            prior = stamp
        require(all(independent_summary(rows, name) == summary for name, summary in case["summary"].items()),
                "independent day and energy aggregation")
    return brackets, slots, need.cache_info().currsize


def main():
    plan = load(HERE / "protocol.json")
    old, original, _, inherited, _, _ = bind(plan)
    source = old.parent_module("audit.py", "resolution_independent_tape")
    report = load(HERE / "results/study.json")
    require(report["freeze_sha256"] == digest(HERE / "freeze.json"), "successor freeze linkage")
    bins = inherited["target_seconds"] // inherited["native_seconds"]
    inputs, exclusions = {}, []
    for day, item in source.source_days(inherited, bins):
        if isinstance(item, dict):
            exclusions.append(item)
        else:
            preceding, power = item
            inputs[day] = list(source.exchange(power, preceding, "ten_second", bins))
    require(exclusions == report["excluded"] and report["june_dates"] + report["evaluation_dates"] == list(inputs),
            "same missing-date disposition and independent source chronology")
    counts = [check_rate(gate, records, inputs, original, inherited, report)
              for gate, records in report["by_power_W"].items()]
    primary = report["by_power_W"][str(plan["primary_directional_cap_W"])][plan["primary_reserve_fraction"]]["summary"]
    base, changed = [primary[name] for name in ("restore_opening", "reserve_only")]
    improves = (Q(changed["delivered_Wh"]) > Q(base["delivered_Wh"])
                and changed["full_service_and_reserve"] >= base["full_service_and_reserve"])
    require(report["primary_criterion_met"] == improves, "primary decision closes")
    approaches, intervals, requirements = map(sum, zip(*counts, strict=True))
    print(json.dumps({"status": "PASS", "policy_day_brackets": approaches, "dispatch_bins": intervals,
                      "distinct_backward_stock_requirements": requirements}))


if __name__ == "__main__":
    main()
