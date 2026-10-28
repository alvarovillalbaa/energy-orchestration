"""Independent feasibility and site-bus accounting; all powers are kW."""

from dataclasses import asdict, dataclass
from functools import lru_cache
import math

from .model import (CRITICAL_SHARE, CURTAILMENT, DEGRADATION, DT, EFF,
                    INITIAL, POWER, STATES, STEP, UNMET)


@dataclass(frozen=True)
class Action:
    next_state: int
    charge: float
    discharge: float
    imported: float
    exported: float
    curtailed: float
    served_critical: float
    served_other: float


def transition(frame, state, next_state):
    if type(next_state) is not int or not 0 <= next_state < STATES:
        raise ValueError("battery state outside declared lattice")
    delta = (next_state - state) * STEP
    charge = max(0.0, delta / (DT * EFF))
    discharge = max(0.0, -delta * EFF / DT)
    if max(charge, discharge) > POWER + 1e-9:
        raise ValueError("battery power limit")
    net = frame.load + charge - frame.pv - frame.wind - discharge
    imported = min(max(net, 0.0), frame.grid)
    exported = min(max(-net, 0.0), frame.grid)
    unmet = max(net - imported, 0.0)
    if unmet > 0 and charge > 0:
        raise ValueError("charging while shedding load")
    critical = frame.load * CRITICAL_SHARE
    other = frame.load - critical
    # Shed noncritical demand first. Curtail surplus after bounded export.
    served_other = max(0.0, other - unmet)
    served_critical = critical - max(0.0, unmet - other)
    if served_critical < -1e-9:
        raise ValueError("infeasible battery discharge/charging transition")
    return Action(next_state, charge, discharge, imported, exported,
                  max(-net - exported, 0.0), max(0.0, served_critical), served_other)


def validate(frame, state, action, *, final=False):
    if not isinstance(action, Action):
        return ["malformed_action"]
    values = asdict(action)
    if any(type(v) not in (int, float) or not math.isfinite(v) for v in values.values()):
        return ["nonfinite_action"]
    errors = []
    if type(action.next_state) is not int or not 0 <= action.next_state < STATES:
        errors.append("state_limit")
    powers = [v for k, v in values.items() if k != "next_state"]
    if min(powers) < -1e-9:
        errors.append("negative_power")
    if max(action.charge, action.discharge) > POWER + 1e-9:
        errors.append("power_limit")
    if action.charge * action.discharge > 1e-9 or action.imported * action.exported > 1e-9:
        errors.append("mutual_exclusivity")
    if max(action.imported, action.exported) > frame.grid + 1e-9:
        errors.append("grid_limit")
    if action.curtailed > frame.pv + frame.wind + 1e-9:
        errors.append("curtailment_limit")
    critical = frame.load * CRITICAL_SHARE
    if action.charge > 1e-9 and action.served_critical + action.served_other < frame.load - 1e-9:
        errors.append("charging_while_shedding")
    if (action.served_critical > critical + 1e-9 or
            action.served_other > frame.load - critical + 1e-9 or
            (action.served_other > 1e-9 and action.served_critical < critical - 1e-9)):
        errors.append("service_priority")
    energy_delta = DT * (EFF * action.charge - action.discharge / EFF)
    if abs((action.next_state - state) * STEP - energy_delta) > 1e-9:
        errors.append("battery_balance")
    if abs(residual(frame, action)) > 1e-9:
        errors.append("site_balance")
    if final and action.next_state < INITIAL:
        errors.append("terminal_inventory")
    return errors


def residual(frame, action):
    return (frame.pv + frame.wind + action.imported + action.discharge -
            action.served_critical - action.served_other - action.charge -
            action.exported - action.curtailed)


def metrics(frame, action):
    unmet_critical = max(0.0, frame.load * CRITICAL_SHARE - action.served_critical) * DT
    unmet_other = max(0.0, frame.load * (1 - CRITICAL_SHARE) - action.served_other) * DT
    expense = action.imported * DT * frame.buy
    revenue = action.exported * DT * frame.sell
    degradation = (action.charge + action.discharge) * DT * DEGRADATION
    curtailment = action.curtailed * DT * CURTAILMENT
    interruption = UNMET * (2 * unmet_critical + unmet_other)
    return {"objective": expense - revenue + degradation + curtailment + interruption,
            "import_expense": expense, "export_revenue": revenue,
            "degradation_proxy": degradation, "curtailment_penalty": curtailment,
            "interruption_penalty": interruption,
            "unmet_critical_kwh": unmet_critical, "unmet_other_kwh": unmet_other,
            "curtailed_kwh": action.curtailed * DT,
            "imported_kwh": action.imported * DT, "exported_kwh": action.exported * DT,
            "delivered_kwh": (action.served_critical + action.served_other) * DT,
            "conversion_loss_kwh": DT * ((1 - EFF) * action.charge +
                                          (1 / EFF - 1) * action.discharge),
            "abs_balance_kwh": abs(residual(frame, action)) * DT,
            "gross_boundary_kwh": DT * (frame.pv + frame.wind + action.imported + action.discharge)}


@lru_cache(maxsize=8192)
def candidates(frame, state, *, final=False):
    result = []
    for nxt in range(STATES):
        try:
            action = transition(frame, state, nxt)
        except ValueError:
            continue
        if not validate(frame, state, action, final=final):
            result.append(action)
    return tuple(result)

