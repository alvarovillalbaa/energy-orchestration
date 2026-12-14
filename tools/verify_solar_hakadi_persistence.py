"""Verify the persistence-dependent counts and continuous-duration coverage."""

import argparse
from fractions import Fraction as Q
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from solar_hakadi_continuous_request import encoded, request
from verify_no_preview_export import OWNER, WORKSPACE, WRAPPER, digest, need, read

HERE = OWNER/"successors/solar-hakadi-persistence-v1"
REQUEST = OWNER/"successors/solar-hakadi-continuous-cutoff-v1/request.json"
STORAGE = WORKSPACE/"storage-density"
SOURCE = STORAGE/"successors/hakadi-persistence-power-v1/results/study.json"
RECEIPT = STORAGE/"docs/results/2026/12-02/hakadi-persistence-power-verification.json"


def voltage_rows(row,key,index):
    return [(Q(x["nominal_cutoff_V"]),Q(x[key][index],10**9)) for x in row["cutoff_probes"]]


def uniform_witness(a,b,scale,power,stock):
    # Work worsens at the smaller persistence. Power worsens at the larger.
    p = [(c,v*scale) for c,v in voltage_rows(b,"terminal_power_nW",0) if v*scale>=power]
    e = [(c,v*scale) for c,v in voltage_rows(a,"terminal_work_nWh",0) if v*scale>=stock]
    need(p and e,"both robust resources possible")
    pc,watts = min(p)
    ec,wh = max(e)
    need(pc<=ec,"a fixed cutoff covers both resources throughout the duration interval")
    return {"equivalent_ms":[a["equivalent_ms"],b["equivalent_ms"]],
            "nominal_cutoff_interval_V":[str(pc),str(ec)],
            "AC_power_lower_W":str(watts),"AC_work_lower_Wh":str(wh)}


def barrier(a,b,scale,power,stock):
    # Power at the earlier duration and work at the later are optimistic.
    ps = voltage_rows(a,"terminal_power_nW",1)
    ws = voltage_rows(b,"terminal_work_nWh",1)
    bound,cp,cw = max((min(power/(p*scale),stock/(w*scale)),cp,cw)
                      for cp,p in ps for cw,w in ws if cw<=cp)
    return {"equivalent_ms":[a["equivalent_ms"],b["equivalent_ms"]],
            "power_barrier_V":str(cp),"work_barrier_V":str(cw),"retention_lower_bound":str(bound)}


def verify():
    plan = read(HERE/"protocol.json")
    need(digest(RECEIPT)==plan["producer_receipt_sha256"] and digest(SOURCE)==plan["producer_study_sha256"],
         "pinned storage producer proof and outcome")
    proof,value = read(RECEIPT),read(SOURCE)
    audit = proof["independent_audit"]
    need(proof["status"]==audit["status"]=="PASS" and proof["byte_identical_replay"]
         and proof["study_sha256"]==audit["study_sha256"]==digest(SOURCE)
         and proof["freeze_sha256"]==value["freeze_sha256"]
         and audit["power_and_work_probes_checked"]==830 and audit["minimax_brackets_checked"]==32
         and audit["audit_version"]=="1.0.1","checked exact producer and audit")
    target = request()
    need(REQUEST.read_bytes()==encoded(target) and digest(REQUEST)==value["request_sha256"],
         "same TalTech power, stock roles and units")
    need(value["units"]=={"power":"terminal_nW_per_series_pair","work":"terminal_nWh_per_series_pair","voltage":"V"},
         "per-series-pair resource units")
    power = Q(target["AC_discharge_W"])
    eta = Q(target["discharge_efficiency"])
    results = {}
    for rate,case in value["rates"].items():
        rows = case["durations"]
        need([r["equivalent_ms"] for r in rows]==plan["persistence_equivalent_ms"] and Q(case["conversion_efficiency"])==eta,
             "complete schedule at the same conversion")
        necessary,witnessed = [q for q in target["queries"] if q["rate"]==rate]
        n = witnessed["strings"]
        need(necessary["strings"]+1==n,"adjacent counts")
        necessary_stock,witness_stock = map(Q,(necessary["required_AC_Wh"],witnessed["required_AC_Wh"]))
        grid = []
        for r in rows:
            smaller,success = r["fits"]
            need([x["query"] for x in r["fits"]]==[necessary,witnessed],"same requested counts and resource importance")
            lo,hi = map(Q,success["required_retained_fraction"])
            need(0<lo<=hi<=1<Q(smaller["required_retained_fraction"][0]),"counts resolved at this duration")
            cutoff = Q(success["witness_nominal_V"])
            item, = [v for v in r["cutoff_probes"] if Q(v["nominal_cutoff_V"])==cutoff]
            p,w = (Q(item[k][0],10**9)*eta*n for k in ("terminal_power_nW","terminal_work_nWh"))
            need(p*hi>=power and w*hi>=witness_stock,"lower witness supplies both resources")
            grid.append({"equivalent_ms":r["equivalent_ms"],"common_derating_supremum_fraction":[str(1-hi),str(1-lo)],
                         "witness_nominal_V":str(cutoff),
                         "inherited_cutoff_comparison":r["inherited_cutoff_comparison"]})
        intervals = list(zip(rows,rows[1:]))
        adequate = [uniform_witness(a,b,n*eta,power,witness_stock) for a,b in intervals]
        insufficient = barrier(rows[0],rows[-1],(n-1)*eta,power,necessary_stock)
        need(Q(insufficient["retention_lower_bound"])>1,"one fewer string excluded at every continuous duration and cutoff")
        upper_d = [barrier(a,b,n*eta,power,witness_stock) for a,b in intervals]
        upper = max(1-Q(r["retention_lower_bound"]) for r in upper_d)
        lower = max(Q(r["common_derating_supremum_fraction"][0]) for r in grid)
        largest_tested_upper = max(Q(r["common_derating_supremum_fraction"][1]) for r in grid)
        best = [r["equivalent_ms"] for r in grid if Q(r["common_derating_supremum_fraction"][1])>=lower]
        need(lower<=min(largest_tested_upper,upper),"ordered common derating bounds")
        results[rate] = {"minimum_strings":n,"grid_results":grid,"positive_duration_inherited_power_fails_from_ms":1,
                         "all_duration_count_witnesses":adequate,"smaller_count_exclusion":insufficient,
                         "best_tested_duration_candidates_ms":best,
                         "best_tested_derating_supremum_fraction":[str(lower),str(largest_tested_upper)],
                         "continuous_derating_supremum_fraction":[str(lower),str(upper)],"continuous_upper_barriers":upper_d}
        need(Q(grid[1]["inherited_cutoff_comparison"]["AC_power_W"][1])<power,
             "old boundary power fails at 1 ms and at larger persistence by monotonicity")
    need(set(results)=={"1","2"},"both rate labels")
    files = target["source_sha256"] | {
        str(p.relative_to(WORKSPACE)):digest(p) for p in (REQUEST, SOURCE, RECEIPT, HERE/"protocol.json",
            OWNER/"tools/verify_no_preview_export.py", OWNER/"tools/solar_hakadi_continuous_request.py", Path(__file__).resolve())
    }
    return {"study":plan["study"],"status":"PASS","AC_discharge_W":str(power),"rates":results,"files_sha256":files}


def staged_replay(certificate, path, python):
    files = {WORKSPACE/p:h for p,h in certificate["files_sha256"].items()} | {path:digest(path)}
    need(sum(p.stat().st_size for p in files)<=4*1024**2,"bounded stage")
    with TemporaryDirectory(prefix="en03-hakadi-persistence-",dir="/private/tmp") as tmp:
        stage = Path(tmp)
        for src,pin in files.items():
            need(src.resolve()==src and src.is_relative_to(WORKSPACE) and digest(src)==pin,"confined checked artifact")
            target = stage/src.relative_to(WORKSPACE)
            target.parent.mkdir(parents=True,exist_ok=True)
            os.link(src,target)
        need(not any(stage.rglob(".git")) and not any((stage/"storage-density").rglob("*.py"))
             and not any((stage/"storage-density").rglob("*.gz")),"Gitless artifact-only consumer")
        cmd = [python,"-I","-S","-B","-c",WRAPPER,str(WORKSPACE),str(Path(__file__).resolve().relative_to(WORKSPACE)),
               str(path.relative_to(WORKSPACE)),"--receipt-sha256",digest(path)]
        got = subprocess.run(cmd,cwd=stage,text=True,capture_output=True,timeout=45)
        need(got.returncode==0,got.stderr)
        cmd[-1]="0"*64
        bad=subprocess.run(cmd,cwd=stage,text=True,capture_output=True,timeout=45)
        need(bad.returncode!=0 and "pinned consumer receipt" in bad.stderr,"incorrect receipt pin refused")
    need(not stage.exists() and all(digest(src)==h for src,h in files.items()),"stage removed and inputs retained")
    print(f"PASS artifact-only replay of {len(files)} files and a wrong receipt pin refusal")


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("path",type=Path)
    opts=cli.add_mutually_exclusive_group(required=True)
    opts.add_argument("--capture",action="store_true")
    opts.add_argument("--receipt-sha256")
    opts.add_argument("--export-python")
    args=cli.parse_args()
    out=verify()
    if args.capture:
        with args.path.open("xb") as writer:
            writer.write(encoded(out))
    else:
        if args.receipt_sha256:
            need(digest(args.path)==args.receipt_sha256,"pinned consumer receipt")
        need(args.path.read_bytes()==encoded(out),"byte-identical joined certificate")
        if args.export_python:
            staged_replay(out,args.path.resolve(),args.export_python)
