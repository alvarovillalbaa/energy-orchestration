"""Join minimum per-cell voltage caps to the fixed TalTech power roles."""

import argparse
from fractions import Fraction as Q
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
ROOT = OWNER.parent
DISPATCH = OWNER / "docs/results/2026/12-03/solar-hakadi-charge-2c-origin-offset-sizing.json"
STORAGE = ROOT / "storage-density"
PRODUCER = STORAGE / "successors/hakadi-charge-2c-offset-voltage-v1"
RECEIPT = STORAGE / "docs/results/2026/12-03/hakadi-charge-2c-offset-voltage-verification.json"
FREEZE = HERE/"freeze.json"
OUT = HERE/"results"


def need(condition, detail):
    if not condition:
        raise ValueError(detail)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def load(path):
    return json.loads(path.read_bytes())


def encode(value):
    return (json.dumps(value,default=str,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()


def claim(path, value):
    with path.open("xb") as file:
        file.write(encode(value))


def bind():
    plan = load(HERE/"protocol.json")
    proof = load(RECEIPT)
    method,result = PRODUCER/"freeze.json",PRODUCER/"results/study.json"
    bound = {DISPATCH:plan["dispatch_sha256"],RECEIPT:plan["storage_verification_sha256"],
             method:proof["freeze_sha256"],result:proof["study_sha256"]}
    for path, expected in bound.items():
        need(path.resolve() == path and path.is_relative_to(ROOT) and digest(path) == expected, "confined pinned artifacts")
    audit = proof["independent_audit"]
    need(proof["status"] == audit["status"] == "PASS" and proof["gitless"] and proof["exact_replay"] and
         audit["study_sha256"] == bound[result] and load(method)["study"] == plan["storage_study"],
         "verified producer result")
    source,dispatch = load(result),load(DISPATCH)
    common = ("count","voltage_tick_V","charge_window_ms","quarter_ms","current_bias_bound_A",
              "voltage_bias_bound_V","tolerance_A","reserve_W","preceding_discharge_label_C")
    need(source["study"] == plan["storage_study"] and source["freeze_sha256"] == bound[method] and
         dispatch["status"] == "PASS" and dispatch["kind"] == "post_2c_archive_minimum_opening_charge_offset" and
         dispatch["cells_per_series_string"] == 2 and all(Q(source[k]) == Q(dispatch[k]) for k in common),
         "same dispatch topology, physical allowances and window")
    target = Q(dispatch["pack_terminal_requirement_W"])
    need(target == Q(source["base_pack_terminal_requirement_W"]) == Q(dispatch["charge_AC_W"])*Q(dispatch["charge_efficiency"])
         and target+Q(dispatch["reserve_W"]) == Q(dispatch["reserve_target_pack_W"]), "same terminal power targets")
    roles = {(r["allowance_mAh"],r["power_role"]):r for r in source["cases"]}
    need(set(roles) == set(product(plan["allowances_mAh"],plan["power_roles"])) and
         len(roles) == len(source["cases"]) == audit["cases"] and
         source["post_2c_samples"] == audit["post_2c_samples"] and
         sum(r["grid_minimum_closed"] for r in roles.values()) == audit["closed_grid_minima"],
         "complete roles and same audited archive coverage")
    freeze = {"study":plan["study"],"binding_sha256":{str(p.relative_to(ROOT)):h for p,h in bound.items()},
              "files_sha256":{n:digest(HERE/n) for n in ("README.md","protocol.json","run_join.py")}}
    return dispatch,source,freeze


def build(dispatch, source, marker):
    tick = Q(dispatch["voltage_tick_V"])
    records, by_allowance = [], {}
    for row in source["cases"]:
        lo,hi = row["last_excluded_cap_ticks"]+1,row["first_attained_cap_ticks"]
        power = source["count"]*sum(Q(w["lower_mean_power_W"]) for w in row["witness"]["windows"])
        target = Q(row["required_terminal_W"])
        allowance,role = row["allowance_mAh"],row["power_role"]
        by_allowance.setdefault(allowance,{})[role] = (lo,hi)
        records.append({"allowance_mAh":allowance,"power_role":role,"last_excluded_cap_ticks":lo-1,
                        "first_attained_cap_ticks":hi,"minimum_cap_bracket_V":[lo*tick,hi*tick],
                        "exact_grid_minimum":row["grid_minimum_closed"],"required_terminal_W":target,
                        "witness_terminal_W":power,"witness_margin_W":power-target})
    reserve = []
    for amount,pair in sorted(by_allowance.items()):
        b0,b1 = pair["dispatch"]
        r0,r1 = pair["dispatch_with_reserve"]
        need(r1 >= b0, "strictness of larger power target")
        reserve.append({"allowance_mAh":amount,"additional_cap_for_reserve_mV":[max(0,r0-b1)*tick*1000,(r1-b0)*tick*1000]})
    low,high = min(by_allowance),max(by_allowance)
    first_possible = by_allowance[high]["dispatch"][0]
    attained = by_allowance[low]["dispatch_with_reserve"][1]
    need(attained >= first_possible, "outer corner bounds are consistent")
    rectangle = {"allowance_mAh_interval":[low,high],
                 "terminal_target_W_interval":[Q(dispatch["pack_terminal_requirement_W"]),Q(dispatch["reserve_target_pack_W"])],
                 "minimum_cap_bracket_V":[first_possible*tick,attained*tick],"exact_grid_minimum":first_possible == attained}
    shared = {k:dispatch[k] for k in ("count","charge_AC_W","dispatch_stock_AC_requirement_Wh","reserve_W")}
    return marker | shared | {"cases":records,"reserve_voltage_difference":reserve,"allowance_power_rectangle":rectangle}


def audit(dispatch, source, saved):
    vstep = Q(dispatch["voltage_tick_V"])
    base = Q(dispatch["charge_AC_W"])*Q(dispatch["charge_efficiency"])
    limits = {"dispatch":base,"dispatch_with_reserve":base+Q(dispatch["reserve_W"])}
    bindings = {}
    closed = 0
    for rec, expected in zip(saved["cases"],source["cases"],strict=True):
        role,amount = rec["power_role"],rec["allowance_mAh"]
        need(role == expected["power_role"] and amount == expected["allowance_mAh"] and
             limits[role] == Q(rec["required_terminal_W"]) == Q(expected["required_terminal_W"]), "exact target and allowance")
        lo,hi = rec["last_excluded_cap_ticks"],rec["first_attained_cap_ticks"]
        vmin,vmax = map(Q,rec["minimum_cap_bracket_V"])
        need(lo == expected["last_excluded_cap_ticks"] and hi == expected["first_attained_cap_ticks"] and
             vmin/vstep == lo+1 <= hi == vmax/vstep and rec["exact_grid_minimum"] == (lo+1==hi) == expected["grid_minimum_closed"],
             "exact excluded and attained voltage limits")
        bindings[amount,role] = vmin,vmax
        closed += lo+1 == hi
        w = expected["witness"]
        left,right = w["windows"]
        need([left["cell"],right["cell"]] == [1,2] and all(Q(s["worst_peak_voltage_ticks"]) <= hi for s in (left,right)), "paired voltage cap")
        delta = Q(w["signed_opening_offset_Ah"])
        q1,q2 = map(Q,w["selected_charges_Ah"])
        ranges = [tuple(map(Q,a["attainable_net_charge_Ah"])) for a in (left,right)]
        need(abs(delta)*1000 <= amount and q2-q1 == delta and all(a <= q <= b for q,(a,b) in zip((q1,q2),ranges,strict=True)),
             "exact charge witness")
        gap = max(abs(Q(a)-Q(b)) for a,b in zip(left["nominal_quarter_means_A"],right["nominal_quarter_means_A"],strict=True))
        need(gap+2*Q(dispatch["current_bias_bound_A"]) <= Q(dispatch["tolerance_A"]), "exact worst-corner quarter gap")
        watt = dispatch["count"]*(Q(left["lower_mean_power_W"])+Q(right["lower_mean_power_W"]))
        need(watt == Q(rec["witness_terminal_W"]) and watt-limits[role] == Q(rec["witness_margin_W"]) >= 0,
             "exact witness clears power role")
    for row in saved["reserve_voltage_difference"]:
        a = row["allowance_mAh"]
        lo,hi = map(Q,row["additional_cap_for_reserve_mV"])
        b,r = (bindings[a,p] for p in ("dispatch","dispatch_with_reserve"))
        need(lo == max(0,(r[0]-b[1])*1000) and hi == (r[1]-b[0])*1000, "reserve voltage difference in millivolts")
    rectangle = saved["allowance_power_rectangle"]
    first,last = min(a for a,_ in bindings),max(a for a,_ in bindings)
    lower = bindings[last,"dispatch"][0]
    upper = bindings[first,"dispatch_with_reserve"][1]
    need(rectangle["allowance_mAh_interval"] == [first,last] and
         list(map(Q,rectangle["terminal_target_W_interval"])) == [limits["dispatch"],limits["dispatch_with_reserve"]] and
         list(map(Q,rectangle["minimum_cap_bracket_V"])) == [lower,upper] and
         rectangle["exact_grid_minimum"] == (lower == upper), "exact monotone outer corner transfer")
    need(saved["dispatch_stock_AC_requirement_Wh"] == dispatch["dispatch_stock_AC_requirement_Wh"], "preserved fixed stock requirement")
    return {"status":"PASS","cases":len(saved["cases"]),"closed_grid_minima":closed,
            "producer_json_only":True,"reserve_comparisons":len(saved["reserve_voltage_difference"]),
            "continuous_allowance_power_rectangle_checked":True}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=("seal","capture","replay","audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    dispatch,source,method = bind()
    if args.action == "seal":
        need(not OUT.exists(), "fresh dispatch cap comparison")
        claim(FREEZE,method)
        print(digest(FREEZE))
        return
    need(load(FREEZE) == method and digest(FREEZE) == args.freeze_sha256, "pinned dispatch cap method")
    marker = {"study":method["study"],"freeze_sha256":args.freeze_sha256}
    first,study = OUT/"first-attempt.json",OUT/"study.json"
    if args.action == "capture":
        OUT.mkdir()
        claim(first,marker)
        claim(study,build(dispatch,source,marker))
        print(digest(study))
        return
    need(load(first) == marker and digest(study) == args.study_sha256, "pinned dispatch cap outcome")
    if args.action == "replay":
        need(encode(build(dispatch,source,marker)) == study.read_bytes(), "byte-identical dispatch cap replay")
        print(args.study_sha256)
    else:
        sys.stdout.buffer.write(encode(audit(dispatch,source,load(study)) | {"study_sha256":args.study_sha256}))


if __name__ == "__main__":
    main()
