"""Rebuild same-support calendar segments and measured midnight links."""

import csv
from datetime import date, datetime, time, timedelta
from fractions import Fraction as Q
import gzip
from typing import NamedTuple


FIVE = timedelta(minutes=5)


def require(condition, label):
    if not condition:
        raise ValueError(label)


class NightWindow(NamedTuple):
    at: datetime
    past: tuple
    target: tuple


def observed_midnight(day, previous, latest):
    past, future = tuple(previous[-30:]), tuple(latest[:30])
    if len(past) == len(future) == 30 and None not in past and None not in future:
        return NightWindow(datetime.combine(day, time()), past, future)
    return None


def connect(previous_end, start):
    return previous_end == start


def rebuild(path, start, end, old, window_chains, accepted, setpoints, scale, match):
    date_tags = [(start + timedelta(days=n)).isoformat() for n in range((end - start).days)]
    first_history = (start - timedelta(days=1)).isoformat()
    tape = {day: [None] * 8640 for day in (first_history, *date_tags)}
    seen = set()
    old_by_day = {}
    for day, row in accepted.items():
        old_by_day.setdefault(day[0], []).append(row)
    with gzip.open(path, "rt", encoding="ascii", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        require(reader.fieldnames == ["source_time", "signed_total_mW"], "original signed-mW input")
        for row in reader:
            day, label = row["source_time"].split()
            if day not in tape:
                continue
            h, m, s = map(int, label.split(":"))
            offset = h * 360 + m * 6 + s // 10
            require(0 <= h < 24 and 0 <= m < 60 and 0 <= s < 60 and s % 10 == 0
                    and (day, offset) not in seen, "unique observed tape slot")
            seen.add((day, offset))
            if row["signed_total_mW"]:
                tape[day][offset] = max(0, int(row["signed_total_mW"]))
    require(set(old) == set(date_tags), "all original source dates")
    restored = []
    omitted = []
    series = []
    pre = first_history
    for day in date_tags:
        midnight = observed_midnight(date.fromisoformat(day), tape[pre], tape[day])
        pre = day
        if midnight:
            restored.append(day)
        else:
            omitted.append(day)
        origins = []
        if midnight:
            demand = Q(sum(midnight.past), 30)
            origins.append((midnight.at, midnight.target, demand, demand))
        for group, ref in zip(window_chains(old[day]), old_by_day.get(day, []), strict=True):
            require((group[0].second, group[-1].second + 300, len(group)) ==
                    (ref["start_second"], ref["stop_second"], ref["windows"]), "same original chain")
            _, mean, balance = zip(*(setpoints(w.past) for w in group), strict=True)
            means = [Q(level, scale) for level in mean]
            ratio, levels = match(means, [Q(level, scale) for level in balance])
            require(ratio == Q(ref["retrospective_match_scale"]) and sum(means) == sum(levels),
                    "preserved retrospective daily-chain match")
            for w, base, adjusted in zip(group, means, levels, strict=True):
                led = w.second // 10
                require(tuple(tape[day][led - 30:led]) == w.past and tuple(tape[day][led:led + 30]) == w.target,
                        "independent source-clock reconstruction of prior sample windows")
                at = datetime.fromisoformat(day) + timedelta(seconds=w.second)
                origins.append((at, w.target, base, adjusted))
        require(sum(r[2] for r in origins) == sum(r[3] for r in origins), "same requested Wh across each date")
        current = []
        for row in origins:
            if current and current[-1][0] + FIVE != row[0]:
                series.append(current)
                current = []
            current.append(row)
        if current:
            series.append(current)
    return series, restored, omitted
