"""Exact opening-stock and capacity bounds at a fixed grid cap."""

from fractions import Fraction as Q

from grid_cap import change


def requirements(tape, cap, plant):
    peak_load = max(tape)
    if peak_load - cap > plant.discharge:
        return {"status": "discharge_power", "slot": tape.index(peak_load), "required_kW": peak_load - cap}

    total = Q(0)
    lowest = highest = worst_drawdown = Q(0)
    prefix_end = highest_end = 0
    interval = (0, 0)
    for end, power in enumerate(tape, 1):
        total += change(power, cap, plant)
        if total < lowest:
            lowest, prefix_end = total, end
        if total > highest:
            highest, highest_end = total, end
        if highest - total > worst_drawdown:
            worst_drawdown, interval = highest - total, (highest_end, end)

    if total < 0:
        return {"status": "terminal_energy", "unbounded_increment_kWh": total}
    return {"status": "feasible", "unbounded_increment_kWh": total,
            "opening_floor_kWh": -lowest, "opening_prefix_end": prefix_end,
            "drawdown_kWh": worst_drawdown, "drawdown_interval": interval,
            "terminal_headroom_kWh": highest - total, "terminal_suffix_start": highest_end}


def minimum_design(bounds, plant):
    constraints = tuple(bounds)
    if any(row["status"] != "feasible" for row in constraints):
        return None
    opening = max(plant.opening, *(r["opening_floor_kWh"] for r in constraints))
    capacity = max(max(r["drawdown_kWh"] for r in constraints),
                   opening + max(r["terminal_headroom_kWh"] for r in constraints))
    return {"opening_kWh": opening, "capacity_kWh": capacity}


def classify(bounds, design, plant):
    if design is None:
        return bounds["status"]
    opening_change = design["opening_kWh"] > plant.opening
    capacity_change = design["capacity_kWh"] > plant.capacity
    return {(False, False): "original", (True, False): "opening_only", (False, True): "capacity_only",
            (True, True): "opening_and_capacity"}[opening_change, capacity_change]
