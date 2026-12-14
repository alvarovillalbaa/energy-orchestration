"""Bind EN-01 data and reconstruct the producer's whole-day support."""

from collections import Counter
import csv
from datetime import date
import gzip
from hashlib import sha256
import json
from pathlib import Path
from typing import NamedTuple


HERE = Path(__file__).resolve().parent


class Window(NamedTuple):
    day: str
    second: int
    anchor: int
    regime: str
    target: tuple


def require(condition, label):
    if not condition:
        raise ValueError(label)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def load(path):
    return json.loads(path.read_bytes())


def bind(plan, root):
    source, projection = (root / plan[name] for name in ("producer_result", "projection"))
    require(digest(source) == plan["producer_result_sha256"] and digest(projection) == plan["projection_sha256"],
            "immutable EN-01 result and measurement tape")
    producer = load(source)
    require(producer["version"] == plan["producer_version"]
            and producer["source_projection_sha256"] == plan["projection_sha256"], "producer version and digest")
    return projection, producer


def cohort(plan, source, producer):
    inherited = producer["source_dispositions"]
    bins = {day: [None] * 8640 for day in inherited}
    with gzip.open(source, "rt", encoding="ascii", newline="") as stream:
        reader = csv.DictReader(stream, strict=True)
        require(reader.fieldnames == ["source_time", "signed_total_mW"], "signed AC milli-watt units")
        previous = ""
        for row in reader:
            label, raw = row["source_time"], row["signed_total_mW"]
            day, time = label.split()
            h, m, s = map(int, time.split(":"))
            require(previous < label and 0 <= h < 24 and 0 <= m < 60 and 0 <= s < 60 and s % 10 == 0,
                    "strict native time order")
            previous = label
            if day in bins and raw:
                bins[day][h * 360 + m * 6 + s // 10] = max(0, int(raw))
    threshold = plan["recent_range_W"] * 1000
    parts = {"development": {}, "calibration": {}, "holdout": {}}
    for day, points in bins.items():
        when = date.fromisoformat(day)
        split = "development" if day <= plan["development_end"] else (
            "calibration" if day <= plan["calibration_end"] else "holdout"
        )
        require(split == inherited[day]["split"] and (split != "holdout" or day[:7] in plan["holdout_months"]),
                "declared whole-day split")
        require(when.year == 2023, "registered archival year")
        stats = Counter()
        windows = []
        for origin in range(30, 8640, 30):
            prior = points[origin - 30:origin]
            if None in prior:
                stats["missing_history"] += 1
                continue
            anchor = prior[-1]
            if max(prior) - min(prior) >= threshold:
                regime = "variable"
            else:
                regime = "quiet_low" if anchor < threshold else "quiet_generating"
            target = points[origin:origin + 30]
            if None in target:
                stats["missing_target_after_complete_history"] += 1
                continue
            windows.append(Window(day, origin * 10, anchor, regime, tuple(target)))
        stats["complete_windows"] = len(windows)
        require(sum(stats.values()) == 287 and all(stats[k] == v for k, v in inherited[day].items() if k != "split"),
                "exact window grid and verified producer dispositions")
        parts[split][day] = windows
    require([len(x) for x in parts.values()] == [15, 15, 62], "whole-day denominators")
    for name, days in parts.items():
        require(sum(map(len, days.values())) == producer["windows_per_split"][name], "all producer windows reconstructed")
    return parts
