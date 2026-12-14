"""Independently reconstruct forecast vintages, service and bus accounting."""

from collections import Counter
from fractions import Fraction as Q
from pathlib import Path
import json


HERE = Path(__file__).resolve().parent


def median(values):
    sorted_values = sorted(values)
    count = len(sorted_values)
    return (sorted_values[(count - 1) // 2] + sorted_values[count // 2]) / 2


def check():
    protocol = json.loads((HERE / "protocol.json").read_bytes())
    r = json.loads((HERE / "results/study.json").read_bytes())
    physical = r["physical"]
    capacity, rate, eta = (Q(physical[k]) for k in ("capacity", "rate", "eta"))
    grid = Q(protocol["cap_grid_W"], 1000)
    days, cards, steps, forecast_cells = Counter(), 0, 0, 0
    history = []
    for row in r["days"]:
        status = row["status"]
        days[status] += 1
        if status not in ("analyzed", "no_charge"):
            assert "arms" not in row
            continue
        previous = history[-protocol["profile_days"]:]
        assert [day for day, _ in previous] == row["forecast_vintage_days"]
        assert all(day < row["day"] for day, _ in previous)
        background = list(map(Q, row["background_kW"]))
        forecasts = [list(map(Q, x)) for x in row["forecasts_kW"]]
        for h, prediction in enumerate(forecasts):
            assert len(prediction) == 24 - h
            for j, b in enumerate(prediction, h):
                expect = median([values[j] for _, values in previous]) if previous else background[h - 1] if h else 0
                assert b == expect
                forecast_cells += 1
        history.append((row["day"], background))
        expected = {}
        for start, end, energy, limit in row["windows"]:
            assert start not in expected
            expected[start] = (end, Q(energy), Q(limit))
        cards += len(expected)
        for name, arm in row["arms"].items():
            inputs = []
            peak = stock = imported = total_put = total_take = Q(0)
            for h, item in enumerate(arm["hours"]):
                cap, ev, start, end, put, take, imp = (Q(item[k]) for k in
                    ("cap_kW", "ev_kWh", "stock_before_kWh", "stock_after_kWh", "charge_kWh",
                     "discharge_kWh", "import_kWh"))
                inputs.append(ev)
                assert cap >= peak and (cap / grid).denominator == 1
                metered = background[h] + ev
                reference = metered if name.endswith("tracking") else forecasts[h][0] + ev
                admitted_surplus = min(-reference, -metered, rate, (capacity - stock) / eta)
                supplied = min(reference - cap, metered, eta * stock, rate)
                assert (put, take) == (max(0, admitted_surplus), max(0, supplied))
                assert start == stock and (end - start + take / eta) / eta == put
                assert 0 <= end <= capacity and put * take == 0 and min(put, take, ev) >= 0
                assert imp == max(0, metered - take + put)
                peak, stock = max(peak, imp), end
                imported += imp
                total_put += put
                total_take += take
                steps += 1
            served = set()
            for start, (end, energy, limit) in expected.items():
                assert sum(inputs[start:end]) == energy and max(inputs[start:end]) <= limit
                served.update(range(start, end))
            assert len(inputs) == 24 and all(e == 0 for h, e in enumerate(inputs) if h not in served)
            assert peak == Q(arm["peak_kW"]) and imported == Q(arm["import_kWh"])
            assert total_put == Q(arm["charged_kWh"]) and total_take == Q(arm["discharged_kWh"])
            assert stock == Q(arm["terminal_stock_kWh"])
            assert total_put - total_take - stock == Q(arm["conversion_loss_kWh"])
    assert all(days[k] == r["counts"][k] for k in days)
    assert cards == r["counts"]["sessions"] and steps == r["counts"]["modeled_hourly_actions"]
    return {"status": "PASS", "completed_profile_days": len(history), "forecast_cells": forecast_cells,
            "session_cards": cards, "hourly_balances": steps}


if __name__ == "__main__":
    print(json.dumps(check(), sort_keys=True))
