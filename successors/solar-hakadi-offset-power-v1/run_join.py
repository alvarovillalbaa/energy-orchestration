"""Reconcile certified Hakadi recharge power with the fixed TalTech dispatch."""

import argparse
from fractions import Fraction as Q
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OWNER = HERE.parents[1]
DISPATCH = OWNER / "docs/results/2026/12-03/solar-hakadi-charge-2c-origin-offset-sizing.json"
STORAGE = ROOT / "storage-density"
PRODUCER = STORAGE / "successors/hakadi-charge-2c-offset-power-v1"
RECEIPT = STORAGE / "docs/results/2026/12-03/hakadi-charge-2c-offset-power-verification.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"


def need(condition, detail):
    if not condition:
        raise ValueError(detail)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def load(path):
    return json.loads(path.read_bytes())


def encode(value):
    return (json.dumps(value, default=str, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode()


def claim(path, value):
    data = encode(value)
    with path.open("xb") as file:
        file.write(data)


def bind():
    plan = load(HERE / "protocol.json")
    receipt = load(RECEIPT)
    result = PRODUCER / "results/study.json"
    method = PRODUCER / "freeze.json"
    files = {DISPATCH: plan["dispatch_sha256"], RECEIPT: plan["storage_verification_sha256"],
             result: receipt["study_sha256"], method: receipt["freeze_sha256"]}
    for path, expected in files.items():
        need(path.resolve() == path and path.is_relative_to(ROOT) and digest(path) == expected, "confined verified artifact")
    proof = receipt["independent_audit"]
    need(receipt["status"] == proof["status"] == "PASS" and receipt["exact_replay"] and receipt["gitless"]
         and proof["study_sha256"] == files[result] and plan["storage_study"] == load(method)["study"],
         "verified producer method and literal replay")
    storage = load(result)
    dispatch = load(DISPATCH)
    need(storage["study"] == plan["storage_study"] and storage["freeze_sha256"] == files[method]
         and dispatch["status"] == "PASS" and dispatch["kind"] == "post_2c_archive_minimum_opening_charge_offset",
         "same physical-coordinate scope")
    names = ("count","charge_window_ms","quarter_ms","voltage_tick_V","current_bias_bound_A",
             "voltage_bias_bound_V","tolerance_A","preceding_discharge_label_C","reserve_W")
    need(all(Q(storage[name]) == Q(dispatch[name]) for name in names)
         and Q(storage["base_pack_terminal_requirement_W"]) == Q(dispatch["pack_terminal_requirement_W"])
         and Q(storage["dispatch_pack_power_with_reserve_W"]) == Q(dispatch["reserve_target_pack_W"])
         and Q(dispatch["charge_AC_W"])*Q(dispatch["charge_efficiency"]) == Q(dispatch["pack_terminal_requirement_W"])
         and dispatch["cells_per_series_string"] == 2, "same power target, biases and string topology")
    need([cap["cap_ticks"] for cap in storage["cap_results"]] == [case["cap_ticks"] for case in dispatch["cases"]]
         and proof["cases"] == sum(len(cap["cases"]) for cap in storage["cap_results"]), "complete matching cap and allowance grid")
    names = ("README.md","protocol.json","run_join.py")
    freeze = {"study": plan["study"], "binding_sha256": {str(p.relative_to(ROOT)): h for p,h in files.items()},
              "files_sha256": {p: digest(HERE/p) for p in names}}
    return dispatch, storage, freeze


def compare(lo,hi,target):
    if lo is not None and lo >= target:
        return "attained"
    if hi < target:
        return "excluded"
    return "unresolved"


def build(dispatch, storage, marker):
    efficiency = Q(dispatch["charge_efficiency"])
    base,reserve = (Q(dispatch[key]) for key in ("pack_terminal_requirement_W","reserve_target_pack_W"))
    result = []
    for section in storage["cap_results"]:
        cap = section["cap_ticks"]
        rows = []
        smallest = {}
        for case in section["cases"]:
            lo,hi = (Q(k) if k is not None else None for k in case["maximum_pack_power_W"])
            allowance = case["offset_allowance_mAh"]
            state = {}
            for name,target in (("dispatch",base),("dispatch_with_reserve",reserve)):
                state[name] = compare(lo,hi,target)
                if state[name] == "attained":
                    smallest.setdefault(name, allowance)
            rows.append({"opening_offset_allowance_mAh": allowance, "producer_status": case["status"],
                         "available_pack_power_W": [lo,hi], "available_charge_AC_W": [lo/efficiency if lo is not None else None,hi/efficiency],
                         "terminal_margin_over_dispatch_W": [lo-base if lo is not None else None, hi-base],
                         "terminal_margin_over_dispatch_with_reserve_W": [lo-reserve if lo is not None else None, hi-reserve],
                         "dispatch_verdicts": state})
        result.append({"cap_ticks": cap, "first_attaining_registered_allowance_mAh": smallest, "allowances": rows})
    return marker | {k: dispatch[k] for k in ("count","charge_AC_W","dispatch_stock_AC_requirement_Wh","reserve_W")} | {"cap_results": result}


def audit(dispatch, storage, result):
    base = Q(dispatch["pack_terminal_requirement_W"])
    targets = {"dispatch": base, "dispatch_with_reserve": base+Q(dispatch["reserve_W"])}
    eta = Q(dispatch["charge_efficiency"])
    tol = Q(dispatch["tolerance_A"])
    bias = Q(dispatch["current_bias_bound_A"])
    witness_count = 0
    labels = {"attained":0, "excluded":0, "unresolved":0}
    for producer,consumer in zip(storage["cap_results"],result["cap_results"],strict=True):
        cap = producer["cap_ticks"]
        need(cap == consumer["cap_ticks"], "verified source cap")
        passing = {key: [] for key in targets}
        for case,row in zip(producer["cases"],consumer["allowances"],strict=True):
            allowance = row["opening_offset_allowance_mAh"]
            need(allowance == case["offset_allowance_mAh"] and row["available_pack_power_W"] == case["maximum_pack_power_W"],
                 "same allowance and exact source enclosure")
            bounds = [None if value is None else Q(value) for value in row["available_pack_power_W"]]
            converted = [None if x is None else Q(x)*eta for x in row["available_charge_AC_W"]]
            need(converted == bounds,
                 "literal conversion between AC and terminal power")
            for name,target in targets.items():
                column = "terminal_margin_over_" + name + "_W"
                lo,hi = (Q(x) if x is not None else None for x in row[column])
                need([None if lo is None else lo+target,hi+target] == bounds, "exact pointwise margin")
                verdict = row["dispatch_verdicts"][name]
                if verdict == "attained":
                    need(lo is not None and lo >= 0, "attaining archived terminal lower power meets target")
                    passing[name].append(allowance)
                elif verdict == "excluded":
                    need(hi < 0, "certified upper power below target")
                else:
                    need(verdict == "unresolved" and (lo is None or lo < 0) and hi >= 0, "threshold overlaps enclosure")
                labels[verdict] += 1
            witness = case["witness"]
            if witness is None:
                need(bounds[0] is None, "no invented lower power")
                continue
            windows = witness["windows"]
            d = Q(witness["signed_opening_offset_Ah"])
            charges = list(map(Q,witness["selected_charges_Ah"]))
            need(abs(d)*1000 <= allowance and charges[1]-charges[0] == d, "witness charge-coordinate match")
            for cell,window,charge in zip((1,2),windows,charges,strict=True):
                a,b = map(Q,window["attainable_net_charge_Ah"])
                need(window["cell"] == cell and Q(window["worst_peak_voltage_ticks"]) <= cap
                     and a <= charge <= b, "witness charge range and voltage cap")
            means = zip(*(w["nominal_quarter_means_A"] for w in windows),strict=True)
            need(max(abs(Q(a)-Q(b)) for a,b in means)+2*bias <= tol
                 and sum(Q(w["lower_mean_power_W"]) for w in windows)*storage["count"] == bounds[0],
                 "literal worst-corner quarter and power readback")
            witness_count += 1
        need(consumer["first_attaining_registered_allowance_mAh"] == {k:min(v) for k,v in passing.items() if v},
             "first passing allowance on the registered grid")
    return {"status":"PASS","verified_thresholds":sum(labels.values()),"verified_witnesses":witness_count,
            "threshold_verdicts":labels}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal","capture","replay","audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    dispatch,storage,method = bind()
    if args.action == "seal":
        need(not OUT.exists(), "fresh offset-power join")
        claim(FREEZE,method)
        print(digest(FREEZE))
        return
    need(load(FREEZE) == method and digest(FREEZE) == args.freeze_sha256, "pinned offset-power join method")
    marker = {"study":method["study"],"freeze_sha256":args.freeze_sha256,
              "source_sha256":method["binding_sha256"]}
    first,study = OUT/"first-attempt.json",OUT/"study.json"
    if args.action == "capture":
        OUT.mkdir()
        claim(first,marker)
        result = build(dispatch,storage,marker)
        audit(dispatch,storage,json.loads(encode(result)))
        claim(study,result)
        print(digest(study))
        return
    need(load(first) == marker and digest(study) == args.study_sha256, "pinned offset-power join result")
    if args.action == "replay":
        need(encode(build(dispatch,storage,marker)) == study.read_bytes(), "exact offset-power join")
        print(args.study_sha256)
    else:
        report = audit(dispatch,storage,load(study))
        sys.stdout.buffer.write(encode(report | {"study_sha256":args.study_sha256}))


if __name__ == "__main__":
    main()
