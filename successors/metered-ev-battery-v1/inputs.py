"""Read metered net and an independently versioned EV schedule."""

from collections import Counter
import csv
from datetime import datetime, timedelta, timezone
from fractions import Fraction as Q
from hashlib import file_digest, sha256
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
WORKSPACE = HERE.parents[2]
METERS = WORKSPACE / "energy-orchestration/successors/metered-peak-shaving-v1"
EV = WORKSPACE / "demand-flexibility/successors/causal-ev-shift-v1"
HOUR = timedelta(hours=1)


def require(condition, label):
    if not condition:
        raise ValueError(label)


def load(path):
    return json.loads(path.read_bytes())


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def encoded(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), default=str) + "\n").encode()


def check_pins(base, pins):
    for name, expected in pins.items():
        require(digest(base / name) == expected, f"unchanged input {name}")


def hourly_registers(path, columns, start, end):
    values = {}
    previous = None
    with path.open(newline="", encoding="utf-8-sig") as stream:
        rows = csv.DictReader(stream)
        require({"utc_timestamp", "interpolated", *columns} <= set(rows.fieldnames)
                and len(set(rows.fieldnames)) == len(rows.fieldnames),
                "meter schema")
        for row in rows:
            stamp = datetime.fromisoformat(row["utc_timestamp"])
            require(stamp.utcoffset() == timedelta(0) and stamp == stamp.replace(
                minute=0, second=0, microsecond=0) and (previous is None or stamp > previous),
                "ordered unique UTC hour labels")
            previous = stamp
            if start - HOUR <= stamp < end:
                cells = tuple(Q(row[name]) if row[name].strip() else None for name in columns)
                tags = set(re.findall(r"[a-z0-9_]+", row["interpolated"].casefold()))
                values[stamp] = cells, tags
    return values


def interval(values, columns, stamp):
    if stamp not in values or stamp - HOUR not in values:
        return "absent_hour", None
    (before, left_tags), (after, right_tags) = values[stamp - HOUR], values[stamp]
    if None in (*before, *after):
        return "missing_counter", None
    if columns & (left_tags | right_tags):
        return "marked_interpolation", None
    changes = tuple(b - a for a, b in zip(before, after, strict=True))
    if min(changes) < 0:
        return "decreasing_counter", None
    imported, exported, pv, ev = changes
    if imported - exported + pv < ev:
        return "negative_background", None
    return "available", changes


def clock_schedule(ev, extension, event):
    starts = [i for i, power in enumerate(ev) if power > 0 and (i == 0 or ev[i - 1] == 0)]
    ends = [i for i, power in enumerate(ev, 1) if power > 0 and (i == len(ev) or ev[i] == 0)]
    command = [Q(0)] * len(ev)
    boundaries = starts + [len(ev)]
    for index, (start, end) in enumerate(zip(starts, ends, strict=True)):
        next_start = boundaries[index + 1]
        slots = range(start, min(end + extension, next_start))
        outside = [i for i in slots if i not in event]
        inside = [i for i in slots if i in event]
        energy = sum(ev[start:end])
        rate = max(ev[start:end])
        external = min(energy, len(outside) * rate)
        for group, allocation in ((outside, external), (inside, energy - external)):
            for hour in group:
                command[hour] = allocation / len(group)
        require(sum(command[i] for i in slots) == energy
                and all(0 <= command[i] <= rate for i in slots), "full offered EV service")
    return command, len(starts)


def paired_days(protocol):
    producer = load(EV / "results/study.json")
    producer_audit = load(EV / "results/audit.json")
    ev_protocol = load(EV / "protocol.json")
    source_binding = load(EV.parent / "metered-ev-shift-v1/source-binding.json")
    acquisition = load(METERS / "acquisition.json")
    require(producer["status"] == producer_audit["status"] == "PASS"
            and producer["version"] == ev_protocol["version"]
            and producer["freeze_sha256"] == producer_audit["freeze_sha256"] == digest(EV / "freeze.json")
            and producer["counts"] == producer_audit["counts"]
            and protocol["extension_hours"] == ev_protocol["extension_hours"], "accepted EN-05 result")
    require(source_binding["producer_freeze_sha256"] == digest(METERS / "freeze.json")
            and source_binding["acquisition_sha256"] == digest(METERS / "acquisition.json")
            and source_binding["release"] == acquisition["index"]
            and source_binding["license"] == acquisition["license"], "common archive lineage")
    start, end = (datetime.fromisoformat(protocol[key]).replace(tzinfo=timezone.utc)
                  for key in ("first_day_utc", "last_day_exclusive_utc"))
    columns = [f'{protocol["site"]}_{feed}' for feed in protocol["feeds"]]
    tags = {column.casefold() for column in columns}
    metadata = load(METERS / acquisition["bodies"]["metadata"]["path"])
    units = {field["name"]: field.get("unit") for field in metadata["schemas"]["60min"]["fields"]}
    require(metadata["version"] == protocol["dataset_version"]
            and all(units.get(column) == "kWh" for column in columns), "four cumulative kWh feeds")
    path = METERS / acquisition["bodies"]["hourly"]["path"]
    require(digest(path) == source_binding["hourly_sha256"], "common hourly body")
    values = hourly_registers(path, columns, start, end)
    tape = sha256()
    paired, dispositions, sessions = [], Counter(), 0
    for offset, ev_day in zip(range((end - start).days), producer["days"], strict=True):
        midnight = start + timedelta(days=offset)
        date = midnight.date().isoformat()
        reasons, rows = Counter(), []
        for h in range(24):
            stamp = midnight + h * HOUR
            reason, readings = interval(values, tags, stamp)
            rows.append(readings)
            reasons[reason] += 1
            tape.update(encoded([stamp.isoformat(), reason, readings]))
        require(ev_day["day"] == date and ev_day["quality"] == reasons, "same day and meter quality")
        status = "unavailable"
        row = {"day": date, "quality": dict(reasons)}
        if None not in rows:
            recorded_ev = [ev for _, _, _, ev in rows]
            status = "analyzed"
            if recorded_ev[0] or recorded_ev[-1]:
                status = "boundary_censored"
            elif not any(recorded_ev):
                status = "no_charge"
            if status in ("analyzed", "no_charge"):
                clock, count = clock_schedule(recorded_ev, protocol["extension_hours"],
                                              protocol["event_hours_utc"])
                if status == "analyzed":
                    published = ev_day["arms"]["clock"]["schedule_kWh"]
                    require(clock == list(map(Q, published)) and sum(recorded_ev) == Q(
                        ev_day["recorded_ev_kWh"]), f"exact EN-05 schedule on {date}")
                sessions += count
                row.update(recorded_net=[i - e for i, e, _, _ in rows],
                           recorded_ev=recorded_ev, shifted_ev=clock)
        require(status == ev_day["status"], f"unchanged admissibility on {date}")
        row["status"] = status
        dispositions[status] += 1
        paired.append(row)
    require(tape.hexdigest() == producer["hour_tape_sha256"]
            and sessions == producer["counts"]["sessions"], "exact EN-05 source tape and session count")
    return paired, dict(dispositions), sessions, tape.hexdigest()
