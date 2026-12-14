"""Causal multi-source bus accounting with source-attributed storage delivery."""

import argparse
import hashlib
import json
from pathlib import Path

from collections import defaultdict
from itertools import product
from math import sin, pi
from statistics import mean


def availability(t, climate):
    sun, wind, water, nuclear = climate
    solar = max(0, sin((t % 24 - 6) * pi / 12))
    return {"pv": min(1., solar * sun), "csp": min(1., solar**1.5 * sun),
            "onshore": wind * (.45 + .32 * sin(.56 * t)),
            "offshore": wind * (.58 + .25 * sin(.29 * t + .5)), "run_river": .65 * water,
            "geothermal": .86, "nuclear": .92 * (nuclear if 14 <= t < 28 else 1),
            "wave": .36 + .15 * sin(.49 * t), "tidal": .75 * abs(sin(2 * pi * t / 12.42))}


def score(p, assets, storage, policy, climate, thermal):
    kw = p["capacity_kW"] / len(assets)
    cap, power = (0., 0.) if storage == "none" else (p["storage_kWh"], p["storage_kW"])
    eta_c, eta_d = p["storage_charge_discharge_eta"][storage]
    limits = p["flexible_order_and_limits"]
    budget = {a: kw * bounds[1] * (climate[2] if a == "reservoir" else 1)
              for a, bounds in limits.items() if a in assets}
    history = dict.fromkeys(budget, 0.)
    delivered = defaultdict(float)
    stock = defaultdict(float)
    total = generated = unmet = wasted = conversion = 0.
    for t, heat in enumerate(thermal):
        load = heat + .68 + (.68 if 17 <= t % 24 < 21 else 0)
        total += load
        supply = {k: v * kw for k, v in availability(t, climate).items() if k in assets}
        fixed = sum(supply.values())
        initial = sum(stock.values())
        can_release = min(power, initial * eta_d)
        # Force enough discharge to empty the store by the terminal hour.
        floor = max(0., initial * eta_d - (47-t) * power)
        reserved = max(floor, min(can_release, load - fixed)) if policy == "storage_first" else floor
        target = max(0., load - fixed - reserved)
        for k in budget:
            amount = min(target, kw, budget[k], history[k] + kw * limits[k][0])
            budget[k] -= amount
            target -= amount
            supply[k] = history[k] = amount
        gross = sum(supply.values())
        generated += gross
        excess = gross - load
        discharge = max(floor, min(can_release, -excess))
        room = min(cap, (47-t) * power / eta_d) - initial
        charge = 0. if discharge else max(0., min(power, excess, room / eta_c))
        conversion += charge * (1 - eta_c) + discharge * (1 / eta_d - 1)
        net = gross + discharge - charge
        served = min(net, load)
        unmet += load - served
        wasted += net - served
        # Both clipped generation and unavoidable end-of-window spill
        # share the bus mix. Track each primary family in the store.
        used = served / net if net else 0.
        for k in assets:
            share = stock[k] / initial if initial > 0 else 0.
            charging = charge * supply[k] / gross if gross else 0.
            released = discharge * share
            delivered[k] += used * (supply[k] - charging + released)
            stock[k] += eta_c * charging - released / eta_d
        require(-1e-10 <= min(stock.values()) and sum(stock.values()) <= cap + 1e-10,
                "inventory bounds")
        require(abs(sum(stock.values()) - initial - charge * eta_c + discharge / eta_d) < 1e-9,
                "storage transition")
    require(abs(sum(stock.values())) < 1e-9, "terminal stock")
    require(abs(generated + unmet - total - wasted - conversion) < 1e-8, "independent bus closure")
    require(abs(sum(delivered.values()) - total + unmet) < 1e-8, "source attribution")
    family = defaultdict(float)
    for k, value in delivered.items():
        family[p["families"][k]] += value
    def counts(values, level):
        return sum(x >= level * (total - unmet) / 100 for x in values)
    return [round(x, 6) for x in (total, unmet, wasted, conversion, generated)] + [
        counts(delivered.values(), 1), *[counts(family.values(), l) for l in p["threshold_pct"]],
        unmet < 1e-9]


def experiment(p):
    offers = json.loads((HERE / "offers.json").read_bytes())
    require(len(offers) == 3 and all(set(v) == {"baseline", "treatment"} for v in offers.values()),
            "all thermal offers")
    profiles = {f"{s}/{arm}/{climate}": (p["weather"][climate], values)
                for s, arms in offers.items() for arm, values in arms.items() for climate in p["weather"]}
    require(len(profiles) == 18 and all(len(v) == 48 for _, v in profiles.values()), "48-hour windows")
    options = {}
    leaders = {}
    for portfolio, assets in p["portfolios"].items():
        candidates = {}
        for storage, policy in product(p["storage_charge_discharge_eta"], p["policies"]):
            key = f"{portfolio}/{storage}/{policy}"
            rows = [score(p, assets, storage, policy, *operating) for operating in profiles.values()]
            require(all(r[6] >= r[7] >= r[8] >= r[9] and r[5] >= r[7] for r in rows), "distinct families")
            metrics = {"complete": sum(r[-1] for r in rows), "mean_unmet_kWh": mean(r[1] for r in rows),
                       "mean_spill_kWh": mean(r[2] for r in rows), "mean_loss_kWh": mean(r[3] for r in rows),
                       "mean_families": mean(r[7] for r in rows), "max_families": max(r[7] for r in rows)}
            candidates[key] = (-metrics["complete"], metrics["mean_unmet_kWh"], -metrics["mean_families"],
                               metrics["mean_spill_kWh"] + metrics["mean_loss_kWh"])
            options[key] = {"metrics": metrics, "rows": [",".join(map(str, r)) for r in rows]}
        leaders[portfolio] = min(candidates, key=candidates.get)
    for option in options.values():
        require([r.split(",")[0] for r in option["rows"]] == [r.split(",")[0] for r in next(iter(options.values()))["rows"]],
                "identical requested service")
    return {"winners": leaders, "options": options, "window_order": list(profiles),
            "row_csv": "demand_kWh,unmet_kWh,spill_kWh,loss_kWh,generation_kWh,technologies1pct,families0.1pct,families1pct,families5pct,families10pct,complete",
            "windows": len(profiles) * len(options)}


HERE = Path(__file__).resolve().parent


def require(condition, detail):
    if not condition:
        raise ValueError(detail)


def digest(name):
    return hashlib.sha256((HERE / name).read_bytes()).hexdigest()


def encode(value):
    return (json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n").encode()


def create(name, data):
    with (HERE / name).open("xb") as stream:
        stream.write(data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    for action in ("seal", "capture", "verify"):
        mode.add_argument("--" + action, action="store_true")
    args = parser.parse_args()
    protocol = json.loads((HERE / "protocol.json").read_bytes())
    files = ("protocol.json", "run.py", *protocol.get("files", []))
    hashes = {f: digest(f) for f in files}
    if args.seal:
        create("freeze.json", encode(hashes))
        return
    require(encode(hashes) == (HERE / "freeze.json").read_bytes(), "changed study inputs")
    mark = {"study": protocol["study"], "freeze_sha256": digest("freeze.json")}
    if args.capture:
        create("first-attempt.json", encode(mark))
    require((HERE / "first-attempt.json").read_bytes() == encode(mark), "wrong attempt")
    result = encode(mark | experiment(protocol))
    if args.capture:
        create("result.json", result)
    require(result == (HERE / "result.json").read_bytes(), "replay mismatch")
    print(mark["study"], "PASS", digest("result.json"))


if __name__ == "__main__":
    main()
