"""Independently certify replayed actions and the perfect-foresight peak."""

from fractions import Fraction as Q

from inputs import require


def verify_dispatch(net, action, values, event, capacity, rate, eta, fraction):
    available = Q(0)
    realized = []
    raw_peak = Q(0)
    total_loss = Q(0)
    for h, (before, incoming, outgoing) in enumerate(zip(
            net, action["charge_kWh"], action["discharge_kWh"], strict=True)):
        raw_peak = max(raw_peak, before)
        threshold = max(fraction * raw_peak, max(realized, default=Q(0)))
        after = before + incoming - outgoing
        require(0 <= incoming <= min(rate, max(0, -before))
                and 0 <= outgoing <= min(rate, max(0, before)), f"same bus limits at {h}")
        if before < 0:
            require(incoming == min(-before, rate, (capacity - available) / eta),
                    f"accept available surplus at {h}")
        else:
            require(outgoing == min(rate, eta * available, max(0, before - threshold)),
                    f"hit running peak rule at {h}")
        stock_change = incoming * eta - outgoing / eta
        total_loss += incoming - outgoing - stock_change
        available += stock_change
        require(0 <= available <= capacity, f"state bounds at {h}")
        realized.append(max(Q(0), after))
    require(values["charged_kWh"] == sum(action["charge_kWh"])
            and values["discharged_kWh"] == sum(action["discharge_kWh"])
            and action["terminal_stock_kWh"] == values["terminal_stock_kWh"] == available
            and action["conversion_loss_kWh"] == values["conversion_loss_kWh"] == total_loss,
            "conversion and stock balance")
    require(values["daily_peak_kW"] == max(realized)
            and values["event_peak_kW"] == max(realized[h] for h in event)
            and values["post_event_peak_kW"] == max(realized[max(event) + 1:])
            and values["import_kWh"] == sum(realized), "meter-bus metrics")


def required_initial(net, peak, capacity, rate, eta):
    """Compute minimum required stock by walking backwards from a free terminal state."""
    required = Q(0)
    for hour in reversed(net):
        support = max(0, hour - peak)
        if support > rate:
            return None
        charge = min(rate, max(0, -hour))
        required = max(Q(0), required + support / eta - charge * eta)
        if required > capacity:
            return None
    return required


def verify_optimum(net, result, feasible_peak, capacity, rate, eta):
    peak = result["peak_kW"]
    require(0 <= peak <= feasible_peak and required_initial(net, peak, capacity, rate, eta) == 0,
            "attainable conditional optimum no higher than the evaluated policy")
    certificate = result["certificate"]
    match certificate["kind"]:
        case "nonnegative":
            require(peak == 0, "zero cap certificate")
        case "rate":
            require(peak == net[certificate["hour"]] - rate, "binding rate certificate")
        case "energy":
            start, end, count = (certificate[k] for k in ("start", "end", "count"))
            window = net[start:end + 1]
            support_hours = sorted(window, reverse=True)[:count]
            opening_stock = capacity if start else Q(0)
            increments = sum(min(rate, -load) for load in window if load < 0)
            stock_budget = opening_stock + eta * increments
            require(0 <= start <= end < len(net) and len(support_hours) == count > 0
                    and min(support_hours) >= peak
                    and sum(load - peak for load in support_hours) == eta * stock_budget,
                    "binding contiguous-window certificate")
        case _:
            raise ValueError("registered certificate type")
