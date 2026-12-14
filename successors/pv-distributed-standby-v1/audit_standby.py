"""Audit independent block stock transfer, reductions and energy ledgers."""

import argparse
from collections import Counter
from fractions import Fraction as Q
from functools import cache
import json
import sys

from run_standby import HERE, PARENT, bind, digest, encode, frozen, need, read

sys.path.insert(0, str(PARENT))
from audit_debit import finite_certificate, repeat_certificate
sys.path.pop(0)


def raw_blocks(raw, summary, ceiling, grid):
    values, preceding = raw
    side = grid.fraction_steps * grid.bins
    past = sum(preceding)
    for i in range(0, len(values), grid.bins):
        block = values[i:i + grid.bins]
        lo, hi = (min(block), max(block)) if summary == "mean_and_extrema" else (0, ceiling)
        if lo == hi:
            masses = [(lo, grid.bins)]
        else:
            n_hi, rest = divmod(sum(block) - len(block) * lo, hi - lo)
            masses = [(lo, len(block) - n_hi - bool(rest)), (lo + rest, bool(rest)), (hi, n_hi)]
        yield past, tuple((p * side, n) for p, n in masses if n), tuple(p * side for p in block)
        past = sum(block)


def flow(power, target, cap, grid):
    draw = max(0, target - power)
    credit = min(max(0, power - target), cap)
    return credit * grid.efficiency_num, draw * grid.efficiency_den


def independent_day(blocks, level, per_slot, at_end, cap, capacity, grid):
    flows, max_discharge = [], 0
    for needed, extremes, _ in blocks:
        target = needed * level
        increments = []
        for power, number in extremes:
            charge, withdrawal = flow(power, target, cap, grid)
            max_discharge = max(max_discharge, withdrawal // grid.efficiency_den)
            increments.append(number * (charge - withdrawal - per_slot))
        flows.append((sum(increments), sum(min(0, inc) for inc in increments)))
    flows.append((-at_end, -at_end))

    # A block permits start >= -negative and has maximum guaranteed
    # closing min(start + net, capacity + negative). Compose in reverse
    # for the exact least opening and in forward order from full for validity.
    reserve, headroom, suffix = 0, capacity, 0
    for net, negative in reversed(flows):
        reserve = max(-negative, reserve - net)
        headroom = min(headroom, capacity + negative + suffix)
        suffix += net
    stock = capacity
    breaches = False
    for net, negative in flows:
        breaches |= stock + negative < 0
        stock = min(stock + net, capacity + negative)
    if not breaches:
        need(stock == min(capacity + suffix, headroom), "full-start terminal from independent block composition")
    return (reserve, headroom, suffix), max_discharge > cap, breaches


def independent_carry(bands, runs, order, capacity):
    stock, invalid = {}, {}
    for d, (content, power, drawdown) in bands.items():
        stock[d] = content
        reasons = (["converter_discharge"] if power else []) + (["stock_drawdown"] if drawdown else [])
        if reasons:
            invalid[d] = reasons
    if invalid:
        return {"feasible": False, "invalid_day_profiles": invalid, "carried": None}, None
    decision, reserves = (finite_certificate(stock, runs, capacity, 0) if order == "chronological" else
                          repeat_certificate(stock, capacity, 0))
    return {"feasible": decision["feasible"], "invalid_day_profiles": {}, "carried": decision}, reserves


def bill(rate, placement, grid):
    unit = grid.energy_units_per_Wh
    per_day = Q(rate * 24 * unit, 1000)
    need(per_day.denominator == 1 and (per_day / 8640).denominator == 1, "integer equal-energy placement")
    return (int(per_day / 8640), 0) if placement == "distributed" else (0, int(per_day))


def replay_day(blocks, level, start, placement, cap, capacity, grid, each, final):
    at = trough = crest = start
    inbound = outbound = spill = 0
    for demand, extremes, measured in blocks:
        if placement == "measured":
            values = measured
        else:
            values = [p for p, n in extremes for _ in range(n)]
            if placement == "early_high":
                values.reverse()
            need(len(values) == len(measured) and sum(values) == sum(measured), "exact synthetic order sum")
        for power in values:
            credit, draw = flow(power, level*demand, cap, grid)
            need(draw <= cap * grid.efficiency_den, "converter discharge")
            inbound += credit
            outbound += draw
            virtual = at + credit - draw - each
            excess = max(0, virtual - capacity)
            spill += excess
            at = virtual - excess
            need(at >= 0, "native stock draw supported")
            trough, crest = min(at, trough), max(at, crest)
    at -= final
    need(at >= 0, "end-of-day draw supported even on the final day")
    aux = 8640 * each + final
    need(start + inbound == at + outbound + spill + aux, "energy ledger closure")
    unit = grid.energy_units_per_Wh
    return at, {k: Q(v, unit) for k, v in zip(("opening_Wh", "closing_Wh", "lowest_Wh", "peak_Wh",
                                              "unclipped_charged_Wh", "delivered_from_stock_Wh", "standby_Wh", "capacity_spill_Wh"),
                                             (start, at, min(trough, at), crest, inbound, outbound, aux, spill), strict=True)}


def audit_witnesses(row, sets, runs, facts, decisions, levels, placement, cap, capacity, grid, stats):
    per_slot, final = bill(1000, placement, grid)
    need(set(row["witnesses"]) == {"measured", "early_low", "early_high"}, "exact witness set")
    for name, matrix in row["witnesses"].items():
        for dates, records in zip(runs, matrix, strict=True):
            actual = guarantee = decisions[dates[0]][0]
            for day, card in zip(dates, records, strict=True):
                facts_day = facts[day][0]
                need(actual >= guarantee >= decisions[day][0], "exact robust required opening")
                actual, ledger = replay_day(sets[day], levels[day], actual, name, cap, capacity, grid, per_slot, final)
                guarantee = min(guarantee + facts_day[2], facts_day[1])
                need(decisions[day][1] <= guarantee <= actual and
                     encode(card) == encode(ledger | {"date": day, "guaranteed_closing_Wh": Q(guarantee, grid.energy_units_per_Wh)}),
                     "independent witness ledger and propagated guarantee")
                stats["native_day_ledgers"] += 1


def audit(plan, pin, source, daily, parent, stored):
    _, _, _, grid, ceiling, capacity, data, _ = source
    runs = parent["runs"]
    need(stored["version"] == plan["version"] and stored["freeze_sha256"] == pin and stored["runs"] == runs and
         stored["excluded"] == parent["excluded"] and set(stored["by_gate"]) == set(parent["by_gate"]), "same frozen study context")
    stats = Counter()
    for gate, arms in stored["by_gate"].items():
        cap = int(gate) * grid.power_units_per_W
        need(set(arms) == set(parent["by_gate"][gate]), "complete information arms")
        for arm, orders in arms.items():
            sets = {d: list(raw_blocks(raw, arm, ceiling, grid)) for d, raw in data.items()}
            base = {r["date"]: r["basis_points"] for r in daily["by_gate"][gate][arm]["rows"]}
            need(list(base) == list(data) and all(sum(len(k) for _, _, k in blocks) == 8640 for blocks in sets.values()),
                 "56 complete equal-duration days")

            @cache
            def support(reduction, each, end):
                return {date: independent_day(tape, max(0, base[date] - reduction), each, end, cap, capacity, grid)
                        for date, tape in sets.items()}

            need(set(orders) == {"chronological", "any_order"}, "exact order obligations")
            for order, nodes in orders.items():
                primary = plan["primary"] == {"gate_W": gate, "arm": arm, "order": order}
                zero = parent["by_gate"][gate][arm][order]["zero_debit_optimum_basis_points"]
                need(set(nodes) == set(plan["placements"]), "both equal-energy placements")
                for placement, card in nodes.items():
                    need(set(map(int, card["by_rate_mW"])) == set(plan["standby_mW"]), "all registered levels")

                    def judge(reduction, rate):
                        return independent_carry(support(reduction, *bill(rate, placement, grid)), runs, order, capacity)

                    for tag, row in card["by_rate_mW"].items():
                        stats["rate_cases"] += 1
                        rate = int(tag)
                        if not row["feasible"]:
                            verdict, _ = judge(max(base.values()), rate)
                            need(not verdict["feasible"] and encode(verdict) == encode(row["zero_service_certificate"]),
                                 "no possible service even at zero")
                            stats["zero_service_failures"] += 1
                            continue
                        r = row["minimum_reduction_basis_points"]
                        need(zero <= r <= max(base.values()) and (rate != 0 or r == zero), "same baseline reduction")
                        verdict, reserves = judge(r, rate)
                        need(verdict["feasible"] and encode(verdict) == encode(row["certificate"]), "sufficiency of minimum recut")
                        previous = judge(r - 1, rate)[0] if r else None
                        need((previous is None or not previous["feasible"]) and encode(previous) == encode(row["preceding_certificate"]),
                             "strict lower predecessor failure")
                        stats["rejected_predecessors"] += r > 0
                        levels = {d: max(0, base[d] - r) for d in data}
                        loss = sum((base[d] - levels[d]) * sum(p for p, _, _ in seq) for d, seq in sets.items())
                        lost_delivery = Q(loss * grid.bins * grid.efficiency_den, grid.energy_units_per_Wh)
                        need(lost_delivery == Q(row["lost_ac_delivery_Wh"]) and
                             r - zero == row["additional_reduction_vs_zero_basis_points"], "equal delivery accounting")
                        if primary and rate == 1000:
                            audit_witnesses(row, sets, runs, support(r, *bill(rate, placement, grid)), reserves,
                                            levels, placement, cap, capacity, grid, stats)
                    if primary:
                        boundary = card["original_target_frontier"]
                        maximum, top = boundary["maximum_mW"], max(plan["standby_mW"])
                        verdict, _ = judge(0, maximum)
                        beyond = judge(0, maximum + 1)[0] if maximum < top else None
                        need(0 <= maximum <= top and boundary["censored_at_cap"] == (maximum == top) and verdict["feasible"] and
                             (beyond is None or not beyond["feasible"]) and encode(verdict) == encode(boundary["at_boundary"]) and
                             encode(beyond) == encode(boundary["next_mW"]), "exact milliwatt frontier")
                        stats["frontiers"] += 1
    return stats


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freeze-sha256", required=True)
    pin = parser.parse_args().freeze_sha256
    plan = read(HERE / "protocol.json")
    frozen(plan, pin)
    directory = HERE / "results"
    need(read(directory / "first-attempt.json") == {"exclusive": True, "freeze_sha256": pin}, "pinned exclusive attempt")
    path = directory / "study.json"
    stats = audit(plan, pin, *bind(plan), read(path))
    print(json.dumps({"status": "PASS", "study_sha256": digest(path), **stats}))


if __name__ == "__main__":
    main()
