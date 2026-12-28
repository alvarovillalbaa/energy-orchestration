"""Read the signed solar projection and size with exact native increments."""

import csv
import gzip
from fractions import Fraction as Q
from itertools import groupby
from math import lcm


WIDTH = 90
QUARTERS = 95
MILLIWATTS_PER_KW = 10**6
SECONDS_PER_HOUR = 3600


def check(ok, message):
    if not ok:
        raise ValueError(message)


def profiles(path, exchange):
    expected = dict(exchange["dates"])
    support = exchange["source"]["modeled_support_mW"]
    admitted = {}
    rows = accepted = 0
    previous = ""
    with gzip.open(path, "rt", encoding="ascii", newline="") as stream:
        records = csv.reader(stream, strict=True)
        check(next(records) == ["source_time", "signed_total_mW"], "signed projection columns")
        for day, group in groupby(records, key=lambda line: line[0][:10]):
            observed = {}
            for label, value in group:
                hour, minute, second = map(int, label[11:].split(":"))
                check(previous < label and len(label) == 19 and label[10] == " "
                      and 0 <= hour < 24 and 0 <= minute < 60 and second in range(0, 60, 10),
                      "chronological ten-second source clock")
                previous = label
                rows += 1
                if value and day in expected:
                    observed[hour * 360 + minute * 6 + second // 10] = max(0, int(value))
            if day not in expected:
                continue
            quarters = expected.pop(day)
            tape = []
            for slot, declared in enumerate(quarters):
                begin = slot * WIDTH
                tagged = all(i in observed for i in range(begin, begin + WIDTH + 1))
                check(tagged == (declared is not None), "exact compact exchange support")
                if tagged:
                    block = tuple(observed[i] for i in range(begin, begin + WIDTH))
                    check([sum(block), min(block), max(block)] == declared[:3] and max(block) <= support,
                          "same quarter sum and attained extrema")
                    tape.append(block)
                    accepted += 1
            check(len(quarters) == QUARTERS, "complete date-position roster")
            if len(tape) == QUARTERS:
                admitted[day] = tuple(tape) + ((0,) * WIDTH,)
    check(not expected, "calendar dates all accounted for")
    return admitted, {"projected_rows_checked": rows, "accepted_quarters_checked": accepted}


class Stock:
    def __init__(self):
        self.net = self.low = self.high = self.drawdown = 0

    def add(self, delta):
        self.net += delta
        self.low = min(self.low, self.net)
        self.high = max(self.high, self.net)
        self.drawdown = max(self.drawdown, self.high - self.net)

    def report(self, unit):
        return {"unbounded_increment_kWh": Q(self.net, unit), "opening_floor_kWh": Q(-self.low, unit),
                "drawdown_kWh": Q(self.drawdown, unit), "terminal_headroom_kWh": Q(self.high - self.net, unit)}


def evaluate_native(quarters, loads, cap, plant):
    check(plant.eta_charge == plant.eta_discharge == Q(9, 10) and plant.hours == Q(1, 4),
          "integer scale for the inherited converter and clock")
    den = lcm(MILLIWATTS_PER_KW, cap.denominator, plant.charge.denominator, *(x.denominator for x in loads))
    power_per_mw = den // MILLIWATTS_PER_KW
    ceiling = int(plant.charge * den)
    clock = SECONDS_PER_HOUR // 10
    native, boundaries = Stock(), Stock()
    largest_deficit = 0
    for measured, load in zip(quarters, loads, strict=True):
        increase = int((cap - load) * den)
        before = native.net
        largest_deficit = max(largest_deficit, -increase - min(measured) * power_per_mw)
        for power in measured:
            slack = increase + power * power_per_mw
            native.add(slack * 100 if slack < 0 else min(slack, ceiling) * 81)
        boundaries.add(native.net - before)
    unit = 90 * clock * den
    return Q(largest_deficit, den), boundaries.report(unit), native.report(unit)
