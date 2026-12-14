"""Find an exact additional import cap from native battery stock constraints."""

from fractions import Fraction as Q
from math import ceil, floor, lcm
from typing import NamedTuple

from native import MILLIWATTS_PER_KW

UNIT = 32400


class Failure(NamedTuple):
    start: int
    end: int
    required: Q


class Tape:
    def __init__(self, quarters, loads, plant):
        if not (plant.eta_charge == plant.eta_discharge == Q(9, 10) and plant.hours == Q(1, 4)):
            raise ValueError("native stock integer scale applies to the inherited efficiencies and clock")
        self.scale = lcm(MILLIWATTS_PER_KW, plant.charge.denominator, plant.discharge.denominator,
                         *(q.denominator for q in loads))
        stride = self.scale // MILLIWATTS_PER_KW
        self.net = tuple(int(load * self.scale) - stride * pv
                         for block, load in zip(quarters, loads, strict=True) for pv in block)
        peak = max(self.net)
        self.maximum = Q(peak, self.scale)
        self.peak_index = self.net.index(peak)
        self.charge = plant.charge
        self.discharge = plant.discharge

    def first_failure(self, cap, opening, capacity):
        scale = lcm(self.scale, cap.denominator, opening.denominator, capacity.denominator)
        factor, offset = scale // self.scale, int(cap * scale)
        ceiling = int(self.charge * scale)
        initial = stock = int(opening * scale * UNIT)
        top = int(capacity * scale * UNIT)
        start = 0
        for end, n in enumerate(self.net, 1):
            slack = offset - n * factor
            stock += slack * 100 if slack < 0 else min(slack, ceiling) * 81
            if stock < 0:
                return Failure(start, end, Q(0))
            if stock >= top:
                start, stock = end, top
        return Failure(start, len(self.net), opening) if stock < initial else None

    def increment(self, cap, a, b):
        scale = lcm(self.scale, cap.denominator)
        factor, offset = scale // self.scale, int(cap * scale)
        top = 81 * int(self.charge * scale)
        return Q(sum(min(top, 81 * slack, 100 * slack)
                     for n in self.net[a:b] for slack in (offset - n * factor,)), scale * UNIT)

    def breakpoints(self, low, high):
        a, b = floor(low * self.scale), ceil(high * self.scale)
        width = int(self.charge * self.scale)
        points = {p for n in self.net for p in (n, n + width) if a < p < b}
        return [low, *(Q(p, self.scale) for p in sorted(points)), high]


def minimum_cap(tape, opening, capacity, original):
    if not Q(0) <= opening <= capacity or original < 0:
        raise ValueError("admissible original cap, capacity and opening stock")
    floor = max(original, tape.maximum - tape.discharge)
    if tape.first_failure(floor, opening, capacity) is None:
        witness = {"kind": "original_cap"} if floor == original else {
            "kind": "discharge_power", "bin": tape.peak_index}
        return {"minimum_cap_kW": floor, "extra_cap_kW": floor - original, "lower_certificate": witness}

    knots = tape.breakpoints(floor, tape.maximum + tape.charge)
    lo, hi = 0, len(knots) - 1
    if tape.first_failure(knots[hi], opening, capacity) is not None:
        raise ValueError("saturating charge recovers the opening on every bin")
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if tape.first_failure(knots[mid], opening, capacity) is None:
            hi = mid
        else:
            lo = mid

    cap, upper = knots[lo], knots[hi]
    obstruction = tape.first_failure(cap, opening, capacity)
    certificate = None
    while obstruction is not None:
        start, end, required = obstruction
        origin = capacity if start else opening
        left = origin - required + tape.increment(cap, start, end)
        right = origin - required + tape.increment(upper, start, end)
        if not left < 0 <= right:
            raise ValueError("a necessary stock interval cuts the bracket")
        cap += (upper - cap) * (-left) / (right - left)
        certificate = {"kind": "stock", "bins": [start, end], "origin_kWh": origin, "required_kWh": required}
        obstruction = tape.first_failure(cap, opening, capacity)
    return {"minimum_cap_kW": cap, "extra_cap_kW": cap - original, "lower_certificate": certificate}
