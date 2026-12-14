"""Read the hash-bound source clock and preserve the supported chronology."""

from collections import Counter
import csv
from datetime import date, datetime, timedelta
import gzip
from typing import NamedTuple

from firm import BINS, require


GRID = 8640
FIVE = timedelta(minutes=5)


class Window(NamedTuple):
    past: tuple
    target: tuple


class Segment(NamedTuple):
    start: datetime
    stop: datetime
    linked: bool
    windows: tuple


def days_between(bounds):
    a, b = map(date.fromisoformat, bounds)
    return [a + timedelta(days=n) for n in range((b - a).days)]


def read_clock(path, days):
    tape = {d.isoformat(): [None] * GRID for d in days}
    seen = {day: bytearray(GRID) for day in tape}
    with gzip.open(path, 'rt', encoding='ascii', newline='') as stream:
        rows = csv.reader(stream, strict=True)
        require(next(rows) == ['source_time', 'signed_total_mW'], 'original mW projection schema')
        for label, signed in rows:
            day, mark = label.split()
            if day not in tape:
                continue
            h, m, s = map(int, mark.split(':'))
            require(0 <= h < 24 and 0 <= m < 60 and 0 <= s < 60 and s % 10 == 0,
                    'native ten-second clock')
            at = h * 360 + m * 6 + s // 10
            require(not seen[day][at], 'unique projected bin')
            seen[day][at] = 1
            if signed:
                tape[day][at] = max(0, int(signed))
    return tape


def segments(days, tape):
    found = []
    dispositions = {}
    midnight_admissions = []
    previous_stop = None
    for day in days:
        key = day.isoformat()
        clock = tape[key]
        prior = tape[(day - timedelta(days=1)).isoformat()]
        midnight = datetime.fromisoformat(key)
        counts = Counter()
        start = stop = None
        windows = []
        for offset in range(0, GRID, BINS):
            history = clock[offset - BINS:offset] if offset else prior[-BINS:]
            future = clock[offset:offset + BINS]
            if None in history or None in future:
                if offset:
                    kind = 'missing_history' if None in history else 'missing_target_after_complete_history'
                    counts[kind] += 1
                if windows:
                    found.append(Segment(start, stop, start == previous_stop, tuple(windows)))
                    previous_stop = stop
                    windows = []
                continue
            when = midnight + timedelta(seconds=10 * offset)
            if not windows:
                start = when
            stop = when + FIVE
            if not offset:
                midnight_admissions.append(key)
            else:
                counts['complete_windows'] += 1
            windows.append(Window(tuple(history), tuple(future)))
        if windows:
            found.append(Segment(start, stop, start == previous_stop, tuple(windows)))
            previous_stop = stop
        dispositions[key] = counts
    return found, dispositions, midnight_admissions
