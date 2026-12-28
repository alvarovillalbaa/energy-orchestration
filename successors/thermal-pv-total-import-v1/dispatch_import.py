"""Exact total-import optimization on the inherited 10-second power tape."""

from fractions import Fraction as Q
from math import lcm

from budget import STORED_PER_KW_STEP
from run_budget import need

BUY = 100
SAVE = 81
BASE = BUY * SAVE


def plan_slots(slots, opening, closing, capacity):
    """Slots are (free/mandatory stock shift, paid headroom, optional discharge, direct grid)."""
    reserve = high_cost = low_cost = closing
    value = 0
    continuation = []
    for free, paid_max, sell_max, direct in reversed(slots):
        continuation.append((reserve, low_cost))
        reserve = max(0, reserve - free - paid_max)
        need(reserve <= capacity, "capacity supports every suffix")
        a = high_cost - free
        b = low_cost + sell_max - free
        high_cost = max(0, min(a, capacity))
        low_cost = max(0, min(b, capacity))
        value += (direct - SAVE*sell_max + (BUY-SAVE)*max(0, a-capacity)
                  + SAVE*max(0, b-capacity))
    need(reserve <= opening, "opening reaches the Bellman feasibility domain")
    optimum = value + (BUY-SAVE)*max(0, high_cost-opening) + SAVE*max(0, low_cost-opening)

    stock, total, grid_paid, local_in, optional, required = opening, 0, 0, 0, 0, 0
    grid_direct = 0
    for (free, paid_max, sell_max, direct), (minimum, valuable) in zip(slots, reversed(continuation), strict=True):
        before = min(capacity, stock + free)
        buy = max(0, minimum - before)
        sell = min(sell_max, max(0, before - valuable))
        new = before + buy - sell
        net_direct = direct - SAVE*sell
        need(0 <= buy <= paid_max and 0 <= sell <= sell_max and not (buy and sell) and
             minimum <= new <= capacity and net_direct >= 0, "feasible attaining actions")
        grid_direct += net_direct
        grid_paid += buy
        local_in += max(0, before - stock)
        required += max(0, -free)
        optional += sell
        stock = new
        total += net_direct + BUY*buy
    need(total == optimum and stock >= closing and
         stock == opening + local_in + grid_paid - optional - required, "exact cost and terminal stock")
    return reserve, total, grid_direct, grid_paid, local_in, optional, required, stock


def evaluate(tape, cap, plant):
    scale = lcm(tape.scale, cap.denominator, plant.opening.denominator, plant.closing.denominator,
                plant.capacity.denominator, plant.charge.denominator, plant.discharge.denominator)
    sample_units, grid = scale // tape.scale, int(cap * scale)
    charge_limit, discharge_limit = int(plant.charge * scale), int(plant.discharge * scale)
    units = scale * STORED_PER_KW_STEP
    opening, closing, capacity = (int(x * units) for x in (plant.opening, plant.closing, plant.capacity))
    slots, surplus, demand = [], 0, 0
    for raw in tape.net:
        net = raw * sample_units
        if net < 0:
            local = min(charge_limit, -net)
            slots.append((SAVE*local, SAVE*min(grid, charge_limit-local), 0, 0))
            surplus -= net
        else:
            mandatory = max(0, net-grid)
            need(mandatory <= discharge_limit, "necessary discharge fits converter")
            direct = min(net, grid)
            optional = min(direct, discharge_limit-mandatory)
            slots.append((-BUY*mandatory, SAVE*min(charge_limit, grid-direct), BUY*optional, BASE*direct))
            demand += net
    reserve, total, direct, paid, free, option, required, closing_stock = plan_slots(slots, opening, closing, capacity)
    ac = scale*2916000
    need(direct + SAVE*(required+option) == BASE*demand and BASE*surplus >= BUY*free and total == direct+BUY*paid,
         "exact AC net-load service and charge balance")
    return {"cap_kW": cap, "minimum_total_import_AC_kWh": Q(total, ac),
            "attaining_direct_import_AC_kWh": Q(direct, ac), "attaining_grid_charge_AC_kWh": Q(BUY*paid, ac),
            "attaining_local_charge_AC_kWh": Q(BUY*free, ac), "optional_discharge_AC_kWh": Q(SAVE*option, ac),
            "total_discharge_AC_kWh": Q(SAVE*(required+option), ac),
            "curtailed_local_AC_kWh": Q(BASE*surplus-BUY*free, ac),
            "closing_kWh": Q(closing_stock, units), "minimum_required_opening_kWh": Q(reserve, units)}
