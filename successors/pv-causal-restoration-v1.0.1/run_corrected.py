"""Repair the prescribed ascending replay while preserving the first study."""

import argparse
from fractions import Fraction as Q
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
FIRST = HERE.with_name("pv-causal-restoration-v1")
FILES = ("README.md","protocol.json","run_corrected.py","audit_corrected.py","tests/test_correction.py")


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def encode(value):
    return (json.dumps(value,default=str,sort_keys=True,separators=(",",":"),allow_nan=False)+"\n").encode()


def need(ok,reason):
    if not ok:
        raise ValueError(reason)


def bind(plan):
    paths = (("freeze.json","parent_freeze_sha256"),("results/first-attempt.json","parent_attempt_sha256"),
             ("results/study.json","parent_result_sha256"))
    for file,key in paths:
        need(digest(FIRST/file)==plan[key],f"pinned initial {file}")
    for name,sha in read(FIRST/"freeze.json")["files_sha256"].items():
        need(digest(FIRST/name)==sha,f"unchanged first method {name}")
    inherited = read(FIRST/"protocol.json")
    need(inherited["level_multipliers"]==plan["level_multipliers"],"same reported levels")
    sys.path.insert(0,str(FIRST))
    try:
        import run_causal as original
        source = original.bind(inherited)
    finally:
        sys.path.pop(0)
    return original,source


def ascending(blocks,groups):
    for b in blocks:
        for p,n in sorted(groups(b.total,b.low,b.high,b.count)):
            for _ in range(n):
                yield p


def reconstruct(plan,bound,pin):
    from viability import extreme, replay, suffixes

    original,(_, (bounds,_,source,_), _) = bound
    spec,grid,projection,read_days,_ = source
    dates,data=read_days(projection,spec)
    previous = {day:dates[i-1] for i,day in enumerate(dates) if i}
    size=int(Q(spec["usable_stock_Wh"])*grid.energy_units_per_Wh)
    ceiling=bounds["generation_ceiling_W"]*1000
    report=read(FIRST/"results/study.json")
    corrections=changed=0
    for label,arms in report["by_gate"].items():
        cap=int(label)*grid.power_units_per_W
        for arm,configs in arms.items():
            for day in configs["rows"]:
                row=day["levels"]["1"]
                if row["blocked_by"]:
                    continue
                date=day["date"]
                blocks=original.day_blocks(data[date],data[previous[date]][-grid.bins:],grid,ceiling,arm,row["basis_points"])
                start=Q(row["candidate_causal_band_Wh"][0])*grid.energy_units_per_Wh
                need(start.denominator==1,"source opening belongs to the stock grid")
                tails=suffixes(blocks,cap,grid)
                policy=row["causal_witnesses"]
                need(policy["early_low"]==policy["early_high"],"preserved aliased first witness")
                ledger=json.loads(encode(replay(blocks,ascending(blocks,extreme),tails,start.numerator,size,cap,grid)))
                changed+=ledger!=policy["early_low"]
                corrections+=1
                policy["early_low"]=ledger
    report.update(version=plan["version"],freeze_sha256=pin,correction={
        "parent_result_sha256":plan["parent_result_sha256"],
        "regenerated_early_low_ledgers":corrections,
        "ledgers_with_changed_values":changed})
    return report


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("freeze","capture","replay"))
    parser.add_argument("--freeze-sha256")
    args=parser.parse_args()
    plan=read(HERE/"protocol.json")
    source=bind(plan)
    freeze=HERE/"freeze.json"
    manifest={"version":plan["version"],"before_corrected_policy_replay":True,
              "files_sha256":{name:digest(HERE/name) for name in FILES}}

    def keep(path,value):
        content=encode(value)
        if args.action=="replay":
            need(path.read_bytes()==content,f"exact replay {path.name}")
        else:
            with path.open("xb") as stream:
                stream.write(content)

    if args.action=="freeze":
        keep(freeze,manifest)
        print(digest(freeze))
        return
    pin=args.freeze_sha256
    need(pin==digest(freeze) and read(freeze)==manifest,"external pin and unchanged witness correction")
    out=HERE/"results"
    if args.action=="capture":
        out.mkdir()
    keep(out/"first-attempt.json",{"freeze_sha256":pin,"exclusive":True})
    result=reconstruct(plan,source,pin)
    keep(out/"study.json",result)
    print(json.dumps({"status":"PASS","correction":result["correction"],"study_sha256":digest(out/"study.json")}))


if __name__=="__main__":
    main()
