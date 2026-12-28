"""Reconcile held-out contiguous windows with the frozen EN-01 cohort."""

from collections import Counter
import csv
import gzip
from hashlib import sha256
import json
from pathlib import Path
from typing import NamedTuple


HERE = Path(__file__).resolve().parent


class Window(NamedTuple):
    second: int
    past: tuple
    target: tuple


def require(condition, label):
    if not condition:
        raise ValueError(label)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def load(path):
    return json.loads(path.read_bytes())


def bind(plan, root):
    files = {name: root / plan[name] for name in ("producer_result", "projection", "parent_result")}
    for name, path in files.items():
        require(digest(path) == plan[name + "_sha256"], f"immutable input {name}")
    parent = load(files["parent_result"])
    producer = load(files["producer_result"])
    require(producer["version"] == plan["producer_version"]
            and producer["source_projection_sha256"] == parent["projection_sha256"] == plan["projection_sha256"]
            and parent["producer_sha256"] == plan["producer_result_sha256"], "linked source and comparator receipts")
    return files["projection"], producer, parent


def read_days(plan, root):
    projection, producer, parent = bind(plan, root)
    inherited = {day: row for day, row in producer["source_dispositions"].items()
                 if row["split"] == "holdout"}
    require(len(inherited) == 62 and all(day[:7] in plan["months"] for day in inherited),
            "registered July and August days")
    tape = {day: [None] * 8640 for day in inherited}
    with gzip.open(projection, "rt", encoding="ascii", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        require(reader.fieldnames == ["source_time", "signed_total_mW"], "declared projection units")
        for row in reader:
            day, label = row["source_time"].split()
            if day in tape and row["signed_total_mW"]:
                h, m, s = map(int, label.split(":"))
                require(s % 10 == 0, "native ten-second grid")
                index = h * 360 + m * 6 + s // 10
                require(tape[day][index] is None, "unique measurement label")
                tape[day][index] = max(0, int(row["signed_total_mW"]))
    days = {}
    counts = {}
    for day, values in tape.items():
        windows = []
        dispositions = Counter()
        for t in range(30, 8640, 30):
            past = tuple(values[t - 30:t])
            target = tuple(values[t:t + 30])
            if None in past:
                dispositions["missing_history"] += 1
            elif None in target:
                dispositions["missing_target_after_complete_history"] += 1
            else:
                windows.append(Window(t * 10, past, target))
        dispositions["complete_windows"] = len(windows)
        require(all(v == dispositions[k] for k, v in inherited[day].items() if k != "split"),
                f"same exact window support on {day}")
        days[day] = windows
        counts[day] = {k: dispositions[k] for k in inherited[day] if k != "split"}
    require(sum(map(len, days.values())) == parent["windows"]["holdout"] == producer["windows_per_split"]["holdout"],
            "all accepted windows")
    return days, counts, parent


def chains(windows):
    current = []
    for row in windows:
        if current and row.second != current[-1].second + 300:
            yield current
            current = []
        if current:
            require(current[-1].target == row.past, "shared causal boundary tape")
        current.append(row)
    if current:
        yield current
