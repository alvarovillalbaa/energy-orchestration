"""Sharp deliverable capacity from robust PV day transfers."""

from typing import NamedTuple


class Day(NamedTuple):
    prefix: int
    suffix: int
    gain: int
    drawdown: int
    discharge: int


def limit(kind, bound, day, **extra):
    return {"kind": kind, "capacity_units": bound, "date": day, **extra}


def chronological(days, runs):
    largest = limit("zero", 0, None)
    opening = {}
    for run in runs:
        tail = 0
        for date in reversed(run):
            day = days[date]
            candidates = (limit("within_day_drawdown", day.drawdown, date),
                          limit("suffix_and_next_reserve", day.suffix + tail, date, next_reserve_units=tail))
            largest = max(largest, *candidates, key=lambda row: row["capacity_units"])
            tail = max(day.prefix, tail - day.gain)
        opening[run[0]] = tail
    return {"minimum_capacity_units": largest["capacity_units"], "limiting_requirement": largest,
            "opening_by_run_start_units": opening}


def arbitrary(days, horizons):
    a = max(days, key=lambda date: days[date].prefix)
    b = max(days, key=lambda date: days[date].suffix)
    g = min(days, key=lambda date: days[date].gain)
    d = max(days, key=lambda date: days[date].drawdown)
    amin, bmax, floor, dip = days[a].prefix, days[b].suffix, days[g].gain, days[d].drawdown
    prefix = [0]
    for _ in range(max(horizons)):
        prefix.append(max(amin, prefix[-1]-floor))
    by_horizon = {}
    baseline = limit("within_day_drawdown", dip, d)
    for h in horizons:
        handoff = limit("suffix_and_arbitrary_reserve", bmax+prefix[h-1], b,
                        future_days=h-1, future_reserve_units=prefix[h-1])
        active = max(baseline, handoff, key=lambda row: row["capacity_units"])
        by_horizon[str(h)] = {"minimum_capacity_units": active["capacity_units"], "common_opening_units": prefix[h],
                              "limiting_requirement": active}

    if floor < 0:
        indefinite = {"minimum_capacity_units": None, "reason": "negative_repeated_day_gain", "date": g,
                      "repeated_day_shortfall_units": -floor}
    else:
        handoff = limit("suffix_and_common_opening", bmax+amin, b, next_opening_date=a, common_opening_units=amin)
        active = max(baseline, handoff, key=lambda row: row["capacity_units"])
        indefinite = {"minimum_capacity_units": active["capacity_units"], "common_opening_units": amin,
                      "limiting_requirement": active}
    return {"bounded": by_horizon, "indefinite": indefinite, "earliest_extremal_dates": {
        "prefix": a, "suffix": b, "least_gain": g, "drawdown": d}}


def sizing(days, runs, horizons, gate):
    blocked = [date for date, day in days.items() if day.discharge > gate]
    if blocked:
        return {"power_infeasible_dates": blocked, "chronological": None, "arbitrary": None}
    return {"power_infeasible_dates": [], "chronological": chronological(days, runs),
            "arbitrary": arbitrary(days, horizons)}


def target_supported(record, capacity, mode):
    if record["power_infeasible_dates"]:
        return False
    body = record["chronological"] if mode == "chronological" else record["arbitrary"]["indefinite"]
    required = body["minimum_capacity_units"]
    return required is not None and required <= capacity
