"""Audit cyclic capacity by backward requirements and an independent forward ledger."""

from collections import Counter
import csv
from datetime import date, timedelta
from fractions import Fraction as Q
import gzip
from itertools import groupby
import json
from pathlib import Path


HERE = Path(__file__).resolve().parent
PROJECTION = HERE.parents[2] / "solar-capture/successors/pv-ten-second-ramps-v1/power.csv.gz"


def backward_need(changes):
    stock = peak = 0
    for _ in range(2):
        for increment in reversed(changes):
            stock = max(0, stock - increment)
            peak = max(peak, stock)
    return peak


def source_days(plan, bins):
    start = date.fromisoformat(plan["first_day"]) - timedelta(days=1)
    stop = date.fromisoformat(plan["end_exclusive"])
    days = {(start + timedelta(days=n)).isoformat(): {} for n in range((stop - start).days)}
    native = plan["native_seconds"]
    with gzip.open(PROJECTION, "rt", newline="", encoding="ascii") as fp:
        rows = csv.DictReader(fp)
        for name, day_rows in groupby(rows, key=lambda row: row["source_time"][:10]):
            if name not in days:
                continue
            for row in day_rows:
                stamp = row["source_time"][-8:]
                assert stamp not in days[name]
                val = row["signed_total_mW"]
                days[name][stamp] = max(int(val), 0) if val else None
    timeline = [f"{t // 3600:02d}:{t % 3600 // 60:02d}:{t % 60:02d}" for t in range(0, 86400, native)]
    clock = {key: [rows.get(stamp) for stamp in timeline] for key, rows in days.items()}
    previous = None
    for key, values in clock.items():
        if previous is not None:
            history = previous[-bins:]
            if None not in values and None not in history:
                yield key, (history, values)
            else:
                yield key, {"date": key, "missing_day_bins": values.count(None), "missing_midnight_history_bins": history.count(None)}
        previous = values


def exchange(values, history, resolution, bins):
    previous = tuple(history)
    for start in range(0, len(values), bins):
        block = tuple(values[start:start + bins])
        demand = sum(previous)
        if resolution == "ten_second":
            yield from ((g * bins, demand, 1) for g in block)
        else:
            yield sum(block), demand, bins
        previous = block


def verify(role, rows, gate, plan, bins, counters):
    eta = Q(plan["round_trip_efficiency"])
    scale = plan["fraction_scale"]
    watts = scale * bins * 1000
    energy = watts * eta.denominator * (3600 // plan["native_seconds"])
    maximum_stock = int(Q(plan["usable_stock_Wh"]) * energy)
    limit = gate * watts
    level = role["maximum_basis_points"]
    for fraction, kind in ((level, "feasible"), (level + 1, "next_infeasible"), (scale, "full_service")):
        value = role[kind]
        if fraction > scale:
            assert value is None
            continue
        raw = [(g * scale - t * fraction, length) for g, t, length in rows]
        delivery = sum(t * fraction * n for _, t, n in rows) * eta.denominator
        deltas = [n * (eta.denominator * power if power < 0 else eta.numerator * min(power, limit)) for power, n in raw]
        peak = max(-p for p, _ in raw)
        peak = max(0, peak)
        net = sum(deltas)
        req = backward_need(deltas) if net >= 0 else None
        assert Q(value["peak_discharge_W"]) == Q(peak, watts)
        assert Q(value["net_possible_Wh"]) == Q(net, energy)
        assert (None if req is None else Q(req, energy)) == (
            None if value["minimum_cyclic_stock_Wh"] is None else Q(value["minimum_cyclic_stock_Wh"]))
        flags = ["discharge_power"] if peak > limit else []
        if req is None:
            flags.append("daily_replenishment")
        elif req > maximum_stock:
            flags.append("capacity")
        assert flags == value["blocked_by"]
        counters["brackets_and_full_service_checks"] += 1
        if kind == "next_infeasible":
            assert flags
        if kind != "feasible":
            continue
        assert not flags
        witness = role["witness"]
        start = Q(witness["opening_Wh"]) * energy
        assert start.denominator == 1
        stock = start.numerator
        minimum = maximum = stock
        accepted_ac = Q(0)
        for increment in deltas:
            updated = min(maximum_stock, stock + increment)
            assert 0 <= updated <= maximum_stock
            if updated > stock:
                accepted_ac += updated - stock
            stock = updated
            minimum, maximum = min(minimum, stock), max(maximum, stock)
        available_ac = sum(max(0, p) * n for p, n in raw)
        assert stock == start and Q(witness["delivered_Wh"]) == Q(delivery, energy)
        assert (Q(witness["lowest_Wh"]), Q(witness["highest_Wh"])) == (Q(minimum, energy), Q(maximum, energy))
        unused = (available_ac - accepted_ac / eta.numerator) * eta.denominator
        assert Q(witness["curtailed_AC_Wh"]) == unused / energy
        counters["periodic_witness_bins"] += len(rows)
        counters["periodic_witnesses"] += 1


def main():
    plan = json.loads((HERE / "protocol.json").read_bytes())
    result = json.loads((HERE / "results/study.json").read_bytes())
    bins = plan["target_seconds"] // plan["native_seconds"]
    rosters = {int(cap): {r["date"]: r for r in score["rows"]} for cap, score in result["by_power_W"].items()}
    assert all(len(roles) == len(result["by_power_W"][str(cap)]["rows"]) for cap, roles in rosters.items())
    omitted = {r["date"]: r for r in result["excluded"]}
    totals = Counter()
    included = set()
    for day, data in source_days(plan, bins):
        if isinstance(data, dict):
            assert omitted.pop(day) == data
            totals["excluded_days"] += 1
            continue
        included.add(day)
        history, values = data
        assert sum(values) * bins == sum(g * n for g, _, n in exchange(values, history, "coarse", bins))
        for cap, by_day in rosters.items():
            for arm in ("ten_second", "energy_preserving_five_minute"):
                verify(by_day[day][arm], list(exchange(values, history, arm, bins)), cap, plan, bins, totals)
    assert not omitted and all(set(roles) == included for roles in rosters.values())
    print(json.dumps({"status": "PASS", "complete_days": len(included), **totals}, sort_keys=True))


if __name__ == "__main__":
    main()
