"""Exact finite-fraction feasibility under a fixed closing reserve."""

from typing import NamedTuple


class Bounds(NamedTuple):
    minimum_opening: int
    uncapped_change: int
    closing_from_full: int

    def serves(self, opening, reserve):
        return (opening >= self.minimum_opening and opening + self.uncapped_change >= reserve
                and self.closing_from_full >= reserve)


def closing_bounds(tape, fraction, limit, capacity, gain, use):
    total = low = high = 0
    for offered, base in tape:
        margin = offered - fraction * base
        if margin < 0:
            if margin < -limit:
                return None
            total += margin * use
        else:
            total += min(margin, limit) * gain
        if total < low:
            low = total
        if total > high:
            high = total
        elif high - total > capacity:
            return None
    return Bounds(-low, total, capacity + total - high)
