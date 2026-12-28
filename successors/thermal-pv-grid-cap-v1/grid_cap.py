"""Exact minimum active-power import cap under continuous battery stock."""

from fractions import Fraction as Q
from typing import NamedTuple


class Plant(NamedTuple):
    hours: Q
    capacity: Q
    opening: Q
    closing: Q
    charge: Q
    discharge: Q
    eta_charge: Q
    eta_discharge: Q


def change(net, cap, plant):
    slack = cap-net
    if slack >= 0:
        return min(slack,plant.charge)*plant.eta_charge*plant.hours
    return slack*plant.hours/plant.eta_discharge


def first_failure(tape, cap, plant):
    stock = origin = plant.opening
    start = 0
    for end, power in enumerate(tape,1):
        stock += change(power,cap,plant)
        if stock >= plant.capacity:
            stock, origin, start = plant.capacity, plant.capacity, end
        minimum = plant.closing if end == len(tape) else Q(0)
        if stock < minimum:
            return start,end,origin,minimum
    return None


def minimum_cap(tape, plant):
    maximum = max(tape)
    power = max(Q(0), maximum-plant.discharge)
    without = max(Q(0),maximum)
    if first_failure(tape,power,plant) is None:
        return {"with_battery_kW":power,"without_battery_kW":without,
                "lower_certificate":{"kind":"discharge_power" if power else "zero_import",
                                     "slot":tape.index(maximum) if power else None}}

    top = maximum+plant.charge
    knots = sorted({power,top} | {g for n in tape for g in (n,n+plant.charge) if power < g < top})
    positive, negative = len(knots)-1,0
    if first_failure(tape,knots[positive],plant) is not None:
        raise ValueError("full charge at every step must attain the reserve")
    while positive-negative > 1:
        middle = (positive+negative)//2
        if first_failure(tape,knots[middle],plant) is None:
            positive = middle
        else:
            negative = middle

    left,right = knots[negative],knots[positive]
    candidate = left
    active = None
    while (obstruction := first_failure(tape,candidate,plant)) is not None:
        a,b,origin,required = obstruction
        region = tape[a:b]
        low = origin-required+sum(change(n,candidate,plant) for n in region)
        high = origin-required+sum(change(n,right,plant) for n in region)
        if not low < 0 <= high:
            raise ValueError("a failing stock expression must have an affine zero by the ceiling")
        candidate += (right-candidate)*(-low)/(high-low)
        active = {"kind":"terminal_stock" if b==len(tape) else "internal_stock",
                  "interval":[a,b],"origin_kWh":origin,"required_kWh":required,
                  "preceding_breakpoint_kW":left}
    return {"with_battery_kW":candidate,"without_battery_kW":without,"lower_certificate":active}
