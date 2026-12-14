"""Exact rejection intervals for a fixed compatible PV history."""

from collections import defaultdict
from fractions import Fraction
from math import ceil, floor

from viability import extreme


def slack_segments(blocks, state, cap, grid, ceiling):
    """Yield closed rational cells and their stock-slack affine functions."""
    block_index, remaining, total = state
    num, den = grid.efficiency_num, grid.efficiency_den
    intercept = slope = 0
    events = defaultdict(int)
    for index in range(block_index, len(blocks)):
        block = blocks[index]
        count, budget = (remaining, total) if index == block_index else (block.count, block.total)
        target = block.target
        slope -= den * count * target
        intercept += den * budget
        for power, quantity in extreme(budget, block.low, block.high, count):
            if not quantity:
                continue
            # AC surplus lost to conversion, then surplus lost to clipping.
            for margin, weight in ((power, den - num), (power - cap, num)):
                if margin > 0 and weight:
                    intercept -= quantity * weight * margin
                    slope += quantity * weight * target
                    if target and margin < target * ceiling:
                        events[Fraction(margin, target)] -= quantity * weight * target
        demand = count * target
        if budget == 0:
            slope += den * demand
        elif budget < demand * ceiling:
            events[Fraction(budget, demand)] += den * demand

    left = Fraction(0)
    for right, slope_change in sorted(events.items()):
        yield left, right, intercept, slope
        intercept -= right * slope_change
        slope += slope_change
        left = right
    yield left, Fraction(ceiling), intercept, slope


def rejected_floor(segments, high, expected_slack):
    """Find the lower edge of the maximal consecutive rejected lattice run."""
    cells = list(segments)
    _, _, intercept, slope = cells[-1]
    if expected_slack >= 0 or intercept + slope * high != expected_slack:
        raise ValueError("fixed-history slack must match the failed trial")
    for left, right, intercept, slope in reversed(cells):
        lo, hi = ceil(left), floor(right)
        if lo > hi:
            continue
        if intercept + slope * hi >= 0:
            return hi + 1
        if intercept + slope * lo >= 0:
            return floor(Fraction(-intercept) / slope) + 1
    raise ValueError("zero service must admit every continuation")
