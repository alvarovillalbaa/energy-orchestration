"""Exact reserve planning and minimum grid charging on a native tape."""

from fractions import Fraction as Q
from math import lcm


STORED_PER_KW_STEP = 32400
AC_CHARGE_PER_KW_STEP = 360


def minimum_paid(slots, opening, closing, capacity):
    """Construct a feasible plan; f and u use the same stored-energy unit."""
    reserve = closing
    needs_after = []
    for f, u in reversed(slots):
        needs_after.append(reserve)
        reserve = max(0, reserve - f - u)
        if reserve > capacity:
            raise ValueError("battery capacity cannot meet remaining stock requirement")
    if reserve > opening:
        raise ValueError("opening stock cannot meet remaining stock requirement")
    stock = opening
    paid = 0
    for (f, u), next_reserve in zip(slots, reversed(needs_after), strict=True):
        free_only = min(capacity, stock + f)
        purchase = max(0, next_reserve - free_only)
        stock = free_only + purchase
        if not (0 <= purchase <= u and next_reserve <= stock <= capacity):
            raise ValueError("just-in-time reserve plan exceeds available headroom")
        paid += purchase
    return reserve, paid


def evaluate_tape(tape, cap, plant):
    scale = lcm(tape.scale, cap.denominator, plant.opening.denominator,
                plant.closing.denominator, plant.capacity.denominator)
    multiplier, grid = scale // tape.scale, int(cap * scale)
    charge = int(plant.charge * scale)
    discharge = int(plant.discharge * scale)
    unit = scale * STORED_PER_KW_STEP
    opening, closing, capacity = (int(value * unit) for value in (plant.opening, plant.closing, plant.capacity))
    slots = []
    direct = 0
    for net_raw in tape.net:
        net = net_raw * multiplier
        if net > grid:
            missing = net - grid
            if missing > discharge:
                raise ValueError("mandatory discharge exceeds the converter")
            slots.append((-100 * missing, 0))
            direct += grid
        else:
            free = min(charge, max(0, -net))
            load_import = max(0, net)
            room = min(charge - free, grid - load_import)
            slots.append((81 * free, 81 * room))
            direct += load_import
    reserve, paid = minimum_paid(slots, opening, closing, capacity)
    charge_ac = Q(paid, unit) / plant.eta_charge
    direct_ac = Q(direct, AC_CHARGE_PER_KW_STEP * scale)
    return {"cap_kW": cap, "minimum_grid_charge_AC_kWh": charge_ac, "direct_grid_AC_kWh": direct_ac,
            "total_grid_AC_kWh": direct_ac + charge_ac, "minimum_required_opening_kWh": Q(reserve, unit)}
