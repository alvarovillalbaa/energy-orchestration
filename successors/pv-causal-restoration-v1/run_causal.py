"""Freeze and replay the causal exact-restoration comparison."""

import argparse
from collections import Counter
from fractions import Fraction as Q
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import sys

from viability import Block, certificate, extreme, replay

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("pv-common-opening-v1")
RECEIPT = OWNER/"docs/results/2026/11-26/pv-common-opening-verification.json"
FILES = ("README.md","protocol.json","viability.py","run_causal.py","audit_causal.py","tests/test_viability.py")
ARMS = ("mean_only","mean_and_extrema")


def need(ok,msg):
    if not ok:
        raise ValueError(msg)


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def encode(x):
    return (json.dumps(x,default=str,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()


def bind(plan):
    need(digest(RECEIPT)==plan["common_opening_receipt_sha256"],"pinned common-opening receipt")
    prior = read(RECEIPT)
    need(prior["status"]=="PASS" and prior["source"]["dataset_doi"]==plan["dataset_doi"],"same source")
    for name,pin in prior["files_sha256"].items():
        need(digest(OWNER/name)==pin,f"unchanged common-opening artifact {name}")
    for name,pin in read(PARENT/"freeze.json")["files_sha256"].items():
        need(digest(PARENT/name)==pin,f"unchanged common-opening method {name}")
    spec = importlib.util.spec_from_file_location("common_opening_parent",PARENT/"study.py")
    parent = importlib.util.module_from_spec(spec)
    sys.path.insert(0,str(PARENT))
    try:
        spec.loader.exec_module(parent)
        sources = parent.bind(read(PARENT/"protocol.json"))
    finally:
        sys.path.pop(0)
    return parent,sources,read(PARENT/"results/study.json")


def day_blocks(powers,history,grid,ceiling,arm,level):
    unit = grid.fraction_steps*grid.bins
    past = sum(history)
    packets = []
    for i in range(0,len(powers),grid.bins):
        block = powers[i:i+grid.bins]
        total = sum(block)
        lo,hi = (min(block),max(block)) if arm=="mean_and_extrema" else (0,ceiling)
        packets.append(Block(grid.bins,total*unit,lo*unit,hi*unit,past*level))
        past = total
    return packets


def proof_card(witness,grid):
    value,(block,remaining,total,lo,hi),future = witness
    u = grid.energy_units_per_Wh
    factor = grid.efficiency_den
    return {"value_Wh":Q(value,u),"block_index":block,"remaining_slots":remaining,
            "remaining_PV_Wh":Q(total*factor,u),
            "feasible_remaining_PV_Wh":[Q(x*factor,u) for x in (lo,hi)],
            "minimum_potential_increment_Wh":Q(future.total,u),"maximum_prefix_loss_Wh":Q(future.prefix,u),
            "minimum_mandatory_discharge_Wh":Q(future.depletion,u)}


def certify_day(parent,levels,powers,history,grid,ceiling,cap,capacity,arm,prior):
    previous = prior["common_per_day"]
    ancestors = parent[0].summaries(powers,history,grid,ceiling)[ARMS.index(arm)]
    inherited = parent[1]
    u = grid.energy_units_per_Wh
    attempts = {}
    for label in levels:
        fraction = int(Q(label)*previous["basis_points"])
        old,b = inherited.limits(inherited.evaluate(ancestors,fraction,cap,grid),cap,capacity)
        need(not b,"registered fraction has an inherited feasible opening")
        old_wh = [Q(t,u) for t in old]
        if label=="1":
            need(old_wh==list(map(Q,previous["feasible"]["opening_band_Wh"])),"unchanged parent-level common stock")
        blocks = day_blocks(powers,history,grid,ceiling,arm,fraction)
        future,band,flags,weakest,tightest = certificate(blocks,cap,capacity,old,grid)
        record = {"basis_points":fraction,"inherited_band_Wh":old_wh,
                  "candidate_causal_band_Wh":[Q(t,u) for t in band],"blocked_by":flags,
                  "lowest_continuation_slack":proof_card(weakest,grid),"greatest_extra_opening_requirement":proof_card(tightest,grid)}
        if label=="1" and not flags:
            unit = grid.fraction_steps*grid.bins
            samples = {"measured":[x*unit for x in powers]}
            for direction, reverse in (("early_low",False),("early_high",True)):
                samples[direction] = (p for b in blocks for p,n in sorted(extreme(b.total,b.low,b.high,b.count),reverse=reverse)
                                       for _ in range(n))
            record["causal_witnesses"] = {k:replay(blocks,sequence,future,band[0],capacity,cap,grid) for k,sequence in samples.items()}
        attempts[label] = record
    return {"date":prior["date"],"levels":attempts}


def describe(rows,labels):
    result = {}
    for name in labels:
        chosen = [r["levels"][name] for r in rows]
        result[name] = {"passed":sum(not o["blocked_by"] for o in chosen),
                        "blocked_by":Counter(reason for o in chosen for reason in o["blocked_by"]),
                        "narrower_opening_band":sum(not o["blocked_by"] and
                               o["candidate_causal_band_Wh"][0]>o["inherited_band_Wh"][0] for o in chosen)}
    return result


def analyze(plan,inputs,pin):
    inherited,(design,source,origin,_),previous = inputs
    spec,grid,projection,read_days,_ = origin
    dates,data = read_days(projection,spec)
    capacity = Q(spec["usable_stock_Wh"])*grid.energy_units_per_Wh
    need(capacity.denominator==1,"exact plant capacity")
    ceiling = design["generation_ceiling_W"]*1000
    known = {}
    excluded = []
    for prev,day in zip(dates,dates[1:]):
        a,b = data[day],data[prev][-grid.bins:]
        na,nb = a.count(None),b.count(None)
        if na or nb:
            excluded.append({"date":day,"missing_day_bins":na,"missing_midnight_history_bins":nb})
        else:
            known[day] = a,b
    need(len(known)==56 and excluded==previous["excluded"],"same complete chronological cohort")
    result = {}
    levels = plan["level_multipliers"]
    for label,arms in previous["by_power_W"].items():
        result[label] = {}
        cap = int(label)*grid.power_units_per_W
        for arm in ARMS:
            need([x["date"] for x in arms[arm]["rows"]]==list(known),"same archived member dates")
            cards = [certify_day((source,inherited),levels,*known[d["date"]],grid,ceiling,cap,capacity.numerator,arm,d)
                     for d in arms[arm]["rows"]]
            result[label][arm] = {"summary":describe(cards,levels),"rows":cards}
    return {"version":plan["version"],"freeze_sha256":pin,"excluded":excluded,"by_gate":result}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action",choices=("freeze","capture","replay"))
    p.add_argument("--freeze-sha256")
    args = p.parse_args()
    design = read(HERE/"protocol.json")
    inputs = bind(design)
    freeze = HERE/"freeze.json"
    manifest = {"version":design["version"],"before_first_causal_restoration_scores":True,
                "files_sha256":{name:digest(HERE/name) for name in FILES}}

    def save(path,record):
        value = encode(record)
        if args.action=="replay":
            need(path.read_bytes()==value,f"exact replay {path.name}")
        else:
            with path.open("xb") as f:
                f.write(value)

    if args.action=="freeze":
        save(freeze,manifest)
        print(digest(freeze))
        return
    pin = args.freeze_sha256
    need(pin==digest(freeze) and read(freeze)==manifest,"external pin and unchanged causal method")
    out = HERE/"results"
    if args.action=="capture":
        out.mkdir()
    save(out/"first-attempt.json",{"freeze_sha256":pin,"exclusive":True})
    card = analyze(design,inputs,pin)
    save(out/"study.json",card)
    print(json.dumps({"status":"PASS","study_sha256":digest(out/"study.json")}))


if __name__=="__main__":
    main()
