"""Audit feasible stock backward and verify a tight necessary inequality."""

import argparse
from collections import Counter
from fractions import Fraction as Q
from itertools import product
from pathlib import Path
from statistics import median

from run_grid_cap import ARMS, BOUNDARIES, OUT, OWNER, bind, digest, encode, marker, need, recorded


def backward(tape, limit, plant):
    needed = plant.closing
    for net in reversed(tape):
        if net > limit:
            discharge = net-limit
            if discharge > plant.discharge:
                return False
            needed += discharge*plant.hours/plant.eta_discharge
        else:
            to_stock = min(limit-net,plant.charge)*plant.hours*plant.eta_charge
            needed = max(0,needed-to_stock)
        if needed > plant.capacity:
            return False
    return needed <= plant.opening


def margin(tape, a, b, cap, start, end, plant):
    # Take the minimum affine branch of each increment independently.
    deltas = (min((cap-n)/plant.eta_discharge, (cap-n)*plant.eta_charge,
                  plant.charge*plant.eta_charge) for n in tape[a:b])
    return start-end+plant.hours*sum(deltas)


def check(tape, plant, row):
    cap = Q(row["with_battery_kW"])
    power = max(Q(0), max(tape)-plant.discharge)
    need(Q(row["without_battery_kW"])==max(0,*tape), "independent no-battery requirement")
    need(cap>=power and backward(tape,cap,plant), "feasible quanta and terminal reserve by backward reconstruction")
    proof = row["lower_certificate"]
    kind = proof["kind"]
    if kind=="zero_import":
        need(cap==0 and proof["slot"] is None,"nonnegative grid-cap lower bound")
    elif kind=="discharge_power":
        i = proof["slot"]
        need(type(i) is int and 0<=i<len(tape) and cap==power==tape[i]-plant.discharge>0,
             "tight discharge-power lower bound")
    else:
        need(kind in ("internal_stock","terminal_stock") and cap>power, "energy binds above discharge floor")
        a,b = proof["interval"]
        need(type(a) is int and type(b) is int and 0<=a<b<=len(tape), "valid binding stock interval")
        origin = plant.opening if a==0 else plant.capacity
        ending = plant.closing if b==len(tape) else Q(0)
        need(Q(proof["origin_kWh"])==origin and Q(proof["required_kWh"])==ending
             and (kind=="terminal_stock")== (b==len(tape)), "valid necessary start and end reserves")
        left = Q(proof["preceding_breakpoint_kW"])
        others = {q for n in tape for q in (n,n+plant.charge) if left<q<cap}
        need(power<=left<cap and not others, "affine interval from the lower breakpoint")
        need(margin(tape,a,b,cap,origin,ending,plant)==0
             and margin(tape,a,b,left,origin,ending,plant)<0, "active affine stock equation excludes every smaller cap")
    return kind


def audit(plan, plant, solar, series, result, pin):
    days, refused, pairs = solar
    need(result["study"]==plan["study"] and result["freeze_sha256"]==pin
         and result["complete_solar_days"]==len(days) and result["contiguous_pairs"]==len(pairs)
         and result["omitted_missing_positions"]==refused, "same complete solar census")
    names = sorted({tag for tag,_ in series})
    matched = {tag:{metric:[] for metric in BOUNDARIES} for tag in names}
    counts = Counter()
    categories = Counter()
    for ((window, pv),tag), row in zip(product(pairs.items(),names),result["rows"],strict=True):
        need(tuple(row["dates"])==window and row["forcing"]==tag and set(row["arms"])==set(ARMS),
             "complete paired forcing and calendar roles")
        for arm in ARMS:
            tape = tuple(n-r for n,r in zip(series[tag,arm],pv,strict=True))
            kind = check(tape,plant,row["arms"][arm])
            categories[kind] += 1
            counts["exact_critical_caps_checked"] += 1
            counts["backward_quarters_checked"] += len(tape)
        for metric in BOUNDARIES:
            matched[tag][metric].append(Q(row["arms"]["treatment"][metric])-Q(row["arms"]["baseline"][metric]))
    expected = {}
    for name, group in matched.items():
        expected[name] = {}
        for metric, values in group.items():
            order = sorted(values)
            expected[name][metric] = {
                "treatment_lowers":sum(v<0 for v in order),
                "unchanged":sum(v==0 for v in order),
                "treatment_raises":sum(v>0 for v in order),
                "change_kW":[order[0],median(order),order[-1]],
            }
    need(encode(result["summary"])==encode(expected),"independent paired summary")
    return {"status":"PASS",**counts,"binding_constraints":dict(categories)}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--thermal-root",type=Path,default=OWNER.parent/"demand-flexibility")
    cli.add_argument("--solar-root",type=Path,default=OWNER.parent/"solar-capture")
    cli.add_argument("--freeze-sha256",required=True)
    cli.add_argument("--study-sha256",required=True)
    args = cli.parse_args()
    *inputs, freeze = bind(args.thermal_root,args.solar_root)
    result = recorded(marker(freeze,args.freeze_sha256),args.study_sha256)
    report = audit(*inputs,result,args.freeze_sha256)
    print(encode(report | {"study_sha256":digest(OUT/"study.json")}).decode(),end="")


if __name__ == "__main__":
    main()
