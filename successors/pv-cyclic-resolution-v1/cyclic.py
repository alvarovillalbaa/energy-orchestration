"""Exact cyclic stock bounds on energy-preserving power tapes."""

from fractions import Fraction as Q
from typing import NamedTuple


class Grid(NamedTuple):
    fraction_steps: int
    bins: int
    seconds: int
    efficiency_num: int
    efficiency_den: int

    @property
    def power_units_per_W(self):
        return self.fraction_steps * self.bins * 1000

    @property
    def energy_units_per_Wh(self):
        return self.power_units_per_W * self.efficiency_den * (3600 // self.seconds)


def tape(powers_mW, history_mW, grid):
    fine, coarse = [], []
    past = sum(history_mW)
    for start in range(0, len(powers_mW), grid.bins):
        block = powers_mW[start:start + grid.bins]
        measured = sum(block)
        fine.extend((g * grid.fraction_steps * grid.bins, past) for g in block)
        coarse.append((measured * grid.fraction_steps, past))
        past = measured
    return fine, coarse


class Capacity(NamedTuple):
    total: int
    required: int | None
    max_deficit: int
    ending_suffix_deficit: int


def capacity(power_tape, level, power_cap, elapsed_bins, grid):
    total = minimum = maximum = drawdown = gain = peak_deficit = 0
    acc, spent = grid.efficiency_num * elapsed_bins, grid.efficiency_den * elapsed_bins
    for generation, demand in power_tape:
        mismatch = generation - level * demand
        if mismatch < 0:
            if -mismatch > peak_deficit:
                peak_deficit = -mismatch
            total += mismatch * spent
        else:
            total += (mismatch if mismatch <= power_cap else power_cap) * acc
        if total < minimum:
            minimum = total
        if total > maximum:
            maximum = total
        if maximum - total > drawdown:
            drawdown = maximum - total
        if total - minimum > gain:
            gain = total - minimum
    required = max(drawdown, gain - total) if total >= 0 else None
    return Capacity(total, required, peak_deficit, maximum - total)


def blockers(result, cap, stock):
    return (["discharge_power"] if result.max_deficit > cap else []) + (
        ["daily_replenishment"] if result.required is None else ["capacity"] if result.required > stock else [])


def maximize(power_tape, cap_W, stock_Wh, elapsed_bins, grid):
    cap = cap_W * grid.power_units_per_W
    stock = stock_Wh * grid.energy_units_per_Wh
    if stock.denominator != 1:
        raise ValueError("stock must lie on the exact energy grid")
    stock = stock.numerator

    def facts(level):
        result = capacity(power_tape, level, cap, elapsed_bins, grid)
        return result, blockers(result, cap, stock)

    full, blocked = facts(grid.fraction_steps)
    if not blocked:
        return grid.fraction_steps, full, None, full, blocked
    low, high = 0, grid.fraction_steps
    feasible, refusal = facts(low)[0], full
    while high - low > 1:
        mid = (low + high) // 2
        estimate, reasons = facts(mid)
        if reasons:
            high, refusal = mid, estimate
        else:
            low, feasible = mid, estimate
    return low, feasible, refusal, full, blocked


def greedy_witness(power_tape, level, cap_W, stock_Wh, elapsed_bins, grid, result):
    cap = cap_W * grid.power_units_per_W
    target = int(stock_Wh * grid.energy_units_per_Wh)
    start = stock = target - result.ending_suffix_deficit
    lowest, highest = stock, stock
    rejected, delivered = 0, 0
    for generation, demand in power_tape:
        mismatch = generation - level * demand
        if mismatch < 0:
            if -mismatch > cap:
                raise ValueError("witness discharge violates power cap")
            stock += mismatch * grid.efficiency_den * elapsed_bins
        else:
            raw = mismatch * grid.efficiency_num * elapsed_bins
            gain = min(mismatch, cap) * grid.efficiency_num * elapsed_bins
            used = min(target - stock, gain)
            stock += used
            rejected += raw - used
        if not 0 <= stock <= target:
            raise ValueError("witness inventory outside the store")
        delivered += level * demand * grid.efficiency_den * elapsed_bins
        lowest, highest = min(lowest, stock), max(highest, stock)
    if stock != start:
        raise ValueError("periodic witness must return to opening stock")
    units = grid.energy_units_per_Wh
    return {"opening_Wh": Q(start, units), "lowest_Wh": Q(lowest, units), "highest_Wh": Q(highest, units),
            "curtailed_AC_Wh": Q(rejected, grid.efficiency_num) * grid.efficiency_den / units,
            "delivered_Wh": Q(delivered, units)}
