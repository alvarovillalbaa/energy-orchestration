"""Explore fixed-nameplate source allocation after incomplete service at maximum family count."""

import argparse
import hashlib
import json
from pathlib import Path

from collections import Counter
import importlib.util
from itertools import product


def candidate(p, weather, thermal, steady, flexible, share, forcing):
    order = p["portfolios"]["broad"]
    rules = p["flexible_order_and_limits"]
    weights = {k: flexible if k in rules else steady if k in {"geothermal", "nuclear"} else 1 for k in order}
    capacities = {k: x * p["capacity_kW"] / sum(weights.values()) for k, x in weights.items()}
    require(abs(sum(capacities.values()) - p["capacity_kW"]) < 1e-10, "matched nameplate")
    budget = {k: capacities[k] * r[1] * (weather[2] if k == "reservoir" else 1) for k, r in rules.items()}
    previous = Counter()
    attributed, stocks = Counter(), Counter()
    ec, ed = p["storage_charge_discharge_eta"]["lithium_ion"]
    power = p["storage_kW"]
    spill = unmet = requested = losses = combined = 0.
    for t, heat in enumerate(thermal):
        load = heat + .68 + .68 * (17 <= t % 24 < 21)
        requested += load
        supply = {k: capacities[k] * v for k, v in forcing(t, weather).items()}
        inventory = stocks.total()
        forced = max(inventory * ed - (47-t) * power, 0)
        short = max(load - sum(supply.values()) - forced, 0)
        offers = {k: min(budget[k], capacities[k], previous[k] + capacities[k] * rules[k][0])
                  for k in rules}
        fraction = min(1., short / sum(offers.values())) if sum(offers.values()) else 0
        for k, value in offers.items():
            output = min(short, value) if share == "priority" else value * fraction
            previous[k] = supply[k] = output
            budget[k] -= output
            short = max(0., short - output)
        made = sum(supply.values())
        combined += made
        out = max(forced, min(max(load - made, 0), power, inventory * ed))
        room = min(p["storage_kWh"], power * (47-t) / ed)
        incoming = 0. if out else min(power, max(0., (room-inventory)/ec), max(0., made-load))
        losses += incoming * (1-ec) + out * (1/ed - 1)
        bus = made + out - incoming
        spill += max(0., bus - load)
        unmet += max(0., load - bus)
        for k in order:
            take = stocks[k] * out / inventory if inventory > 1e-12 else 0
            put = supply[k] * incoming / made if made else 0
            stocks[k] += put * ec - take / ed
            attributed[k] += (supply[k] + take - put) * min(1., load / bus) if bus > 0 else 0
        require(min(stocks.values()) > -1e-9 and stocks.total() <= p["storage_kWh"] + 1e-9, "stocks")
    require(abs(stocks.total()) < 1e-8 and abs(attributed.total() - requested + unmet) < 1e-8
            and abs(combined + unmet - requested - losses - spill) < 1e-8, "source and demand balance")
    families = Counter()
    for k in order:
        families[p["families"][k]] += attributed[k]
    numbers = [sum(x >= .01 * attributed.total() for x in c.values()) for c in (attributed, families)]
    return [unmet < 1e-9, *numbers, round(unmet, 6), round(spill, 6), round(losses, 6)]


def experiment(plan):
    require(digest("../result.json") == plan["parent_result_sha256"], "parent identity")
    spec = importlib.util.spec_from_file_location("parent_model", HERE.parent / "run.py")
    parent = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(parent)
    p, heat, prior = [json.loads((HERE.parent / n).read_bytes())
                      for n in ("protocol.json", "offers.json", "result.json")]
    windows = prior["window_order"]
    old = prior["options"]["broad/lithium_ion/flex_first"]["rows"]
    grid, ranks = {}, {}
    for mode, steady, flex in product(plan["sharing"], plan["steady_weights"], plan["flexible_weights"]):
        key = f"{mode}/{steady}/{flex}"
        rows = []
        for i, label in enumerate(windows):
            case, offer, weather = label.split("/")
            row = candidate(p, p["weather"][weather], heat[case][offer], steady, flex, mode, parent.availability)
            if mode == "priority" and steady == flex == 1:
                encoded = old[i].split(",")
                require(row == [encoded[-1] == "True", int(encoded[5]), int(encoded[7]),
                                *map(float, encoded[1:4])], "equal sizing parent agreement")
            rows.append(row)
        counts = [sum(r[0] and r[2] == 10 for r in rows), sum(r[0] and r[1] == 14 for r in rows),
                  sum(r[0] for r in rows)]
        ranks[key] = (*[-v for v in counts], sum(r[3] for r in rows), sum(r[4] for r in rows))
        grid[key] = {"complete_all_families": counts[0], "complete_all_technologies": counts[1],
                     "complete": counts[2], "windows": rows}
    return {"selected": min(ranks, key=ranks.get), "window_order": windows, "grid": grid,
            "columns": ["complete", "technologies", "families", "unmet_kWh", "spill_kWh", "loss_kWh"]}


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
