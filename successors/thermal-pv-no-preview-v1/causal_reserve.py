"""Use the zero-solar suffix reserve with current-bin PV only."""

from fractions import Fraction as Q
from math import lcm

from budget import STORED_PER_KW_STEP
from dispatch_import import BASE, BUY, SAVE
from run_budget import need


def increment(slack, charge):
    return BUY*slack if slack < 0 else SAVE*min(slack, charge)


def after_quarter_reserves(loads, grid, charge, closing, width):
    """Return each quarter's end reserve plus the initial reserve."""
    end = []
    stock = closing
    for load in reversed(loads):
        delta = increment(grid-load, charge)
        end.append((stock, delta))
        stock = max(0, stock-width*delta)
    return list(reversed(end)), stock


def evaluate(tape, loads, cap, plant, width):
    scale = lcm(tape.scale, cap.denominator, plant.opening.denominator, plant.closing.denominator,
                plant.capacity.denominator, plant.charge.denominator, plant.discharge.denominator)
    grid, charge, discharge = (int(value*scale) for value in (cap, plant.charge, plant.discharge))
    unit = STORED_PER_KW_STEP*scale
    opening, closing, capacity = (int(value*unit) for value in (plant.opening, plant.closing, plant.capacity))
    stride = scale // tape.scale
    scheduled = [int(load*scale) for load in loads]
    reserve_end, initial = after_quarter_reserves(scheduled, grid, charge, closing, width)
    need(len(tape.net) == width*len(loads) and initial <= opening
         and all(end <= capacity and load-grid <= discharge for (end, _), load in zip(reserve_end, scheduled, strict=True)),
         "zero-solar path feasible at the registered cap")

    stock, direct_total, paid_total, local_total, delivered = opening, 0, 0, 0, 0
    highest, margin = 0, stock-initial
    for j, (end, delta) in enumerate(reserve_end):
        a = j*width
        for i, raw in enumerate(tape.net[a:a+width], 1):
            net = raw*stride
            minimum = max(0, end-(width-i)*delta)
            green = min(charge, max(0, -net))
            mandatory = max(0, net-grid)
            direct = max(0, min(net, grid))
            before = min(capacity, stock+SAVE*green-BUY*mandatory)
            paid = max(0, minimum-before)
            optional = min(BUY*min(direct, discharge-mandatory), max(0, before-minimum))
            after = before+paid-optional
            grid_direct = BASE*direct-SAVE*optional
            ac = grid_direct+BUY*paid
            need(0 <= mandatory <= discharge and 0 <= paid <= SAVE*min(grid-direct, charge-green)
                 and minimum <= after <= capacity and 0 <= grid_direct <= ac <= BASE*grid,
                 "feasible current-slot action and future zero-solar reserve")
            paid_total += paid
            local_total += max(0, before-stock)
            delivered += BUY*mandatory+optional
            direct_total += grid_direct
            stock = after
            highest = max(highest, ac)
            margin = min(margin, stock-minimum)
    need(stock >= closing and stock == opening+paid_total+local_total-delivered, "terminal stock and exact energy ledger")
    ac_unit = 2916000*scale
    return {"import_AC_kWh": Q(direct_total+BUY*paid_total, ac_unit),
            "grid_charge_AC_kWh": Q(BUY*paid_total, ac_unit), "local_charge_AC_kWh": Q(BUY*local_total, ac_unit),
            "direct_import_AC_kWh": Q(direct_total, ac_unit), "discharge_AC_kWh": Q(SAVE*delivered, ac_unit),
            "closing_kWh": Q(stock, unit), "minimum_reserve_slack_kWh": Q(margin, unit),
            "required_opening_kWh": Q(initial, unit), "peak_import_kW": Q(highest, BASE*scale)}
