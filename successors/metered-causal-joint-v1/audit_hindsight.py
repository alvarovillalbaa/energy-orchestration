"""Post-capture diagnostic of EV timing and conditional battery regret."""

from fractions import Fraction as Q
from hashlib import sha256
import importlib.util
import sys

from run import HERE, bind, digest, encoded, load


def inherited_model():
    directory = HERE.with_name("metered-ev-battery-v1")
    spec = importlib.util.spec_from_file_location("hindsight_fixed_ev", directory / "model.py")
    model = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(model)
    return model


def validate_bound(net, peak, certificate, physical):
    capacity, rate, eta = physical
    kind = certificate["kind"]
    if kind == "rate":
        lower = net[certificate["hour"]] - rate
    elif kind == "energy":
        start, stop, count = (certificate[k] for k in ("start", "end", "count"))
        window = net[start:stop + 1]
        surplus = sum(min(rate, max(0, -b)) * eta for b in window)
        stock_budget = capacity if start else Q(0)
        lower = (sum(sorted(window, reverse=True)[:count]) - eta * (stock_budget + surplus)) / count
    else:
        assert kind == "nonnegative"
        lower = Q(0)
    assert lower == peak
    stock = Q(0)
    for load in net:
        raw = min(rate, max(0, -load))
        need = max(0, load - peak)
        stock = min(capacity, stock + eta * raw) - need / eta
        assert need <= rate and 0 <= stock <= capacity


def measure(data, model, path):
    physical = tuple(Q(data["physical"][x]) for x in ("capacity", "rate", "eta"))
    output = {}
    for mode in ("tracking", "scheduled"):
        rows = []
        for record in data["days"]:
            if record["status"] != "analyzed":
                continue
            background = list(map(Q, record["background_kW"]))
            row = {"day": record["day"]}
            for policy in ("clock", "joint"):
                arm = record["arms"][f"{policy}_{mode}"]
                net = [b + Q(h["ev_kWh"]) for b, h in zip(background, arm["hours"], strict=True)]
                bound = model.optimum(net, *physical)
                best = bound["peak_kW"]
                validate_bound(net, best, bound["certificate"], physical)
                regret = Q(arm["peak_kW"]) - best
                assert regret >= 0 and best >= Q(record["hindsight_peak_kW"][0])
                row[policy] = {"conditional_peak_kW": best, "battery_regret_kW": regret,
                               "bound_certificate": bound["certificate"]}
            timing = row["joint"]["conditional_peak_kW"] - row["clock"]["conditional_peak_kW"]
            battery = row["joint"]["battery_regret_kW"] - row["clock"]["battery_regret_kW"]
            expected = Q(record["arms"][f"joint_{mode}"]["peak_kW"]) - Q(record["arms"][f"clock_{mode}"]["peak_kW"])
            assert timing + battery == expected
            rows.append(row | {"joint_minus_clock_timing_kW": timing,
                               "joint_minus_clock_battery_regret_kW": battery, "total_kW": expected})
        keys = ("joint_minus_clock_timing_kW", "joint_minus_clock_battery_regret_kW", "total_kW")
        assert len(rows) == 73
        output[mode] = {"rows": rows, "mean_components_kW": {
            k: sum(row[k] for row in rows) / len(rows) for k in keys}}
    return {"version": "en03/metered-causal-joint-hindsight-audit/1.0.0", "status": "PASS",
            "study_sha256": digest(path), "checked_fixed_schedule_optima": 292, "by_actuation": output}


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in ("capture", "replay"):
        raise SystemExit("usage: audit_hindsight.py capture|replay")
    bind(load(HERE / "protocol.json"))
    path = HERE / "results/study.json"
    value = encoded(measure(load(path), inherited_model(), path))
    out = HERE / "results/hindsight-audit.json"
    if sys.argv[1] == "capture":
        with out.open("xb") as writer:
            writer.write(value)
    else:
        assert out.read_bytes() == value
    print(sha256(value).hexdigest())
