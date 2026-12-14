"""Battery replay and exact conditional daily peak bound."""

from fractions import Fraction as Q
import importlib.util

from inputs import HERE

ZERO = Q(0)


def battery_step():
    path = HERE.parent / "metered-peak-floor-v1/policy.py"
    spec = importlib.util.spec_from_file_location("bound_peak_floor_policy", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.step


def dispatch(net, capacity, rate, eta, fraction, step):
    stock = previous_peak = uncontrolled = ZERO
    charge, discharge = [], []
    for load in net:
        uncontrolled = max(uncontrolled, load)
        target = max(fraction * uncontrolled, previous_peak)
        stock, previous_peak, accepted, supplied = step(
            load, stock, previous_peak, target, capacity, rate, eta)
        charge.append(accepted)
        discharge.append(supplied)
    return {
        "charge_kWh": charge,
        "discharge_kWh": discharge,
        "terminal_stock_kWh": stock,
        "conversion_loss_kWh": sum(charge) * (1 - eta) + sum(discharge) * (1 / eta - 1),
    }


def optimum(net, capacity, rate, eta):
    """Find the largest lower bound from rate, prefix and capacity-window constraints."""
    best = ZERO
    certificate = {"kind": "nonnegative"}
    for h, load in enumerate(net):
        bound = load - rate
        if bound > best:
            best = bound
            certificate = {"kind": "rate", "hour": h}
    for start in range(len(net)):
        stock_budget = ZERO if start == 0 else capacity
        for end in range(start, len(net)):
            stock_budget += eta * min(rate, max(ZERO, -net[end]))
            levels = sorted((load for load in net[start:end + 1] if load > 0), reverse=True)
            total = ZERO
            for count, load in enumerate(levels, 1):
                total += load
                bound = (total - eta * stock_budget) / count
                if bound > best:
                    best = bound
                    certificate = {"kind": "energy", "start": start, "end": end, "count": count}
    return {"peak_kW": best, "certificate": certificate}


def metrics(net, event, action=None):
    if action is not None:
        net = [load + c - d for load, c, d in zip(
            net, action["charge_kWh"], action["discharge_kWh"], strict=True)]
    imported = [max(ZERO, load) for load in net]
    return {
        "daily_peak_kW": max(imported),
        "event_peak_kW": max(imported[h] for h in event),
        "post_event_peak_kW": max(imported[max(event) + 1:]),
        "import_kWh": sum(imported),
        "charged_kWh": sum(action["charge_kWh"]) if action else ZERO,
        "discharged_kWh": sum(action["discharge_kWh"]) if action else ZERO,
        "terminal_stock_kWh": action["terminal_stock_kWh"] if action else ZERO,
        "conversion_loss_kWh": action["conversion_loss_kWh"] if action else ZERO,
    }
