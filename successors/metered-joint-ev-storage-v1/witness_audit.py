"""Read back all trajectories and remove excess peak from fixed joint witnesses."""

import argparse
from fractions import Fraction as Q
import importlib.util

from run import HERE, PARENT, digest, encoded, imports, load, require, sources, summarize


def check_witness(background, windows, witness, capacity, rate, eta):
    ev, charge, discharge, stock = (list(map(Q, witness[k])) for k in
                                    ("ev_kWh", "charge_kWh", "discharge_kWh", "stock_kWh"))
    allowed = [False] * len(background)
    for start, stop, energy, ev_rate in windows:
        require(0 <= start < stop <= len(background) and not any(allowed[start:stop]),
                "disjoint inferred windows")
        require(sum(ev[start:stop]) == Q(energy) and max(ev[start:stop]) <= Q(ev_rate), "same EV service")
        allowed[start:stop] = [True] * (stop - start)
    require(all(x >= 0 and (ok or x == 0) for x, ok in zip(ev, allowed, strict=True)), "no EV charging outside")
    net = [b + e for b, e in zip(background, ev, strict=True)]
    imported, loss = [], Q(0)
    require(stock[0] == 0 and len(stock) == len(background) + 1, "day opening stock")
    for b, c, d, a, z in zip(net, charge, discharge, stock[:-1], stock[1:], strict=True):
        require(0 <= c <= min(rate, max(0, -b)) and 0 <= d <= min(rate, max(0, b))
                and c * d == 0, "bus charge source and rate rechecked")
        require(0 <= z <= capacity and z - a == eta * c - d / eta, "exact step accounting")
        loss += c - d - (z - a)
        imported.append(max(Q(0), b + c - d))
    require((max(imported), sum(imported), loss) == tuple(map(Q, (
        witness["peak_kW"], witness["import_kWh"], witness["conversion_loss_kWh"]
    ))), "peak, import and losses reconcile")
    return net


def audit(result_path, pin):
    require(digest(result_path) == pin, "externally pinned first study")
    parent, accepted, _ = sources(load(HERE / "protocol.json"))
    _, model = imports()
    spec = importlib.util.spec_from_file_location("fixed_ev_lower_bound_audit", PARENT / "audit.py")
    original_audit = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(original_audit)
    physical = tuple(map(Q, (parent["capacity_kWh"], parent["bus_rate_kW"], parent["one_way_efficiency"])))
    first = load(result_path)
    output, changed, hours, verified_targets = [], [], 0, 0
    for row, earlier in zip(first["days"], accepted["days"], strict=True):
        require(row["day"] == earlier["day"] and row["status"] == earlier["status"], "same calendar")
        if row["status"] not in ("analyzed", "no_charge"):
            continue
        background = [Q(b) - Q(ev) for b, ev in zip(earlier["recorded_net"], earlier["recorded_ev"], strict=True)]
        joint = row["joint"]
        net = check_witness(background, row["windows"], joint["witness"], *physical)
        hours += len(net)
        peak = Q(joint["attained_upper_kW"])
        bound = model.optimum(net, *physical)
        original_audit.verify_optimum(net, bound, peak, *physical)
        lower, upper = Q(joint["lower_kW"]), bound["peak_kW"]
        require(lower <= upper <= peak, "polished witness inside first bracket")
        if upper < peak:
            changed.append({"day": row["day"], "original_upper_kW": peak, "polished_upper_kW": upper,
                            "lower_kW": lower, "certificate": bound["certificate"]})
        verified_targets += joint["target_met"] and upper <= Q(row["target_kW"])
        require(upper > Q(row["target_kW"]) or joint["target_met"], "polished witness agrees with target decisions")
        output.append({"status": row["status"], "fixed_optima_kW": {k: Q(v) for k, v in row["fixed_optima_kW"].items()},
                       "target_kW": Q(row["target_kW"]),
                       "joint": {"lower_kW": lower, "attained_upper_kW": upper, "target_met": joint["target_met"]}})
    return {"status": "PASS", "study_sha256": pin, "auditor_sha256": digest(HERE / "witness_audit.py"),
            "witnesses": len(output), "hours_rechecked": hours, "analytic_bounds": len(output),
            "target_hits_reproduced_by_same_EV_witness": verified_targets, "tightened_bounds": changed,
            "summary": {tag: summarize([x for x in output if x["status"] == tag])
                        for tag in ("analyzed", "no_charge")}}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("capture", "replay"))
    cli.add_argument("--study-sha256", required=True)
    opts = cli.parse_args()
    result = HERE / "results/study.json"
    data = audit(result, opts.study_sha256)
    receipt = HERE / "results/witness-audit.json"
    if opts.action == "capture":
        with receipt.open("xb") as f:
            f.write(encoded(data))
    else:
        require(receipt.read_bytes() == encoded(data), "exact independent score and witness replay")
    print(encoded({"status": "PASS", "hours": data["hours_rechecked"], "tightened": len(data["tightened_bounds"]),
                   "summary": data["summary"], "sha256": digest(receipt)}).decode().strip())


if __name__ == "__main__":
    main()
