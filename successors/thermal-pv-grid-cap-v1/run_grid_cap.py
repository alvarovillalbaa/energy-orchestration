"""Bind separate solar and thermal evidence and capture the grid-cap study."""

import argparse
from datetime import date, timedelta
from decimal import Decimal
from fractions import Fraction as Q
from hashlib import sha256
import json
from pathlib import Path
from statistics import median

from grid_cap import Plant, minimum_cap


HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
SITE_RECEIPT = "docs/results/2026/11-16/thermal-dispatch-exchange-v1-verification.json"
SITE_COMPARISON = "successors/thermal-dispatch-exchange-v1/results/comparison.json"
PV_PATHS = (
    "docs/results/2026/11-27/pv-compact-dispatch-exchange-verification.json",
    "successors/pv-compact-dispatch-exchange-v1/artifact-manifest.json",
    "successors/pv-compact-dispatch-exchange-v1/quarters.json",
)
THERMAL_PATHS = (
    "docs/results/2026/11-16/thermal-offer-exchange-v1-verification.json",
    "successors/thermal-offer-exchange-v1/results/offers.json.artifact.json",
    "successors/thermal-offer-exchange-v1/results/offers.json",
)
METHOD = ("README.md", "protocol.json", "grid_cap.py", "run_grid_cap.py", "audit_grid_cap.py", "tests/test_grid_cap.py")
OUT = HERE / "results"
FREEZE = HERE / "freeze.json"
ARMS = ("baseline", "treatment")
BOUNDARIES = ("with_battery_kW", "without_battery_kW")


def need(ok, message):
    if not ok:
        raise ValueError(message)


def read(path):
    return json.loads(path.read_bytes(), parse_float=Decimal)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def encode(doc):
    return (json.dumps(doc, sort_keys=True, separators=(",", ":"), default=str, allow_nan=False)+"\n").encode()


def claim(path, doc):
    with path.open("xb") as stream:
        stream.write(encode(doc))


def verified(path, pin):
    need(digest(path)==pin, f"pinned source {path.name}")
    return read(path)


def external(plan, root, prefix, paths, project, scheme):
    receipt, manifest, value = [verified(root / path, plan[f"{prefix}_{role}_sha256"])
                                for role,path in zip(("receipt","artifact","payload"),paths,strict=True)]
    envelope_base = Path(paths[1]).parent if project=="EN-05" else Path()
    need(manifest["project_id"]==project and manifest["payload_schema"]==scheme
         and manifest["payload_sha256"]==plan[f"{prefix}_payload_sha256"]
         and str(envelope_base / manifest["payload_path"])==paths[-1], "external artifact identity and raw payload")
    return receipt, value


def solar_pairs(pv):
    source = pv["source"]
    need(source["schema"]=="en01/pv-compact-dispatch-exchange/1.0.0"
         and source["dataset_doi"]=="10.48726/6hayh-x0h25"
         and (source["quarter_seconds"],source["native_seconds"],source["slots_per_date"])==(900,10,95),
         "same TalTech quarter labels and units")
    maximum = source["modeled_support_mW"]
    current = date(2023,6,1)
    previous = None
    complete, refused, pairs = [], {}, {}
    for label, entries in pv["dates"]:
        need(date.fromisoformat(label)==current and len(entries)==95, "contiguous source calendar and explicit gaps")
        missing = [i for i, block in enumerate(entries) if block is None]
        if missing:
            refused[label] = missing
            previous = None
        else:
            need(all(type(block[0]) is int and 0<=block[0]<=90*maximum for block in entries),
                 "admissible milliwatt counts summed over a quarter")
            tape = tuple(Q(block[0],90*10**6) for block in entries) + (Q(0),)
            complete.append(label)
            if previous:
                pairs[previous[0],label] = previous[1]+tape
            previous = label,tape
        current += timedelta(days=1)
    need(current==date(2023,9,1) and len(complete)==83, "entire known summer source")
    return complete, refused, pairs


def site_series(site, thermal):
    needs = {}
    offers = {row["scenario_id"]:row for row in thermal["offers"]}
    need(len(offers)==3 and thermal["empirical_validation"] is False, "three authored thermal fixtures")
    selected = [row for row in site["rows"] if row["grid_limit_kw"]==4]
    need(len(selected)==6 and all(r["integrated_service_valid"] for r in selected), "six full-service source programs")
    for row in selected:
        tag, arm = row["scenario_id"],row["thermal_arm"]
        offer = offers[tag]
        ledger = row["ledger"]
        need(offer["admissible"] and offer["complete"] and offer["units"]["power"]=="kW"
             and row["thermal_trajectory_id"]==offer["trajectory_ids"][arm] and len(ledger)==192,
             "matched complete thermal program and units")
        for i, item in enumerate(ledger):
            need(item["slot"]==i and item["thermal_hour"]==i//4
                 and item["thermal_requested_kw"]==offer["profiles_kw"][arm][i//4]
                 and item["total_requested_kw"]==item["frame"]["load"]>=0
                 and item["frame"]["wind"]>=0, "same quarter-level load, held thermal commands and wind")
        needs[tag,arm] = tuple(Q(item["frame"]["load"])-Q(item["frame"]["wind"]) for item in ledger)
    need(set(needs)=={(tag,arm) for tag in offers for arm in ARMS}, "complete matched scenarios")
    return needs


def bind(thermal_root, solar_root):
    plan = read(HERE / "protocol.json")
    site_receipt = verified(OWNER / SITE_RECEIPT,plan["site_receipt_sha256"])
    site = verified(OWNER / SITE_COMPARISON,plan["site_comparison_sha256"])
    tr, thermal = external(plan,thermal_root,"thermal",THERMAL_PATHS,"EN-05","en05-thermal-offer-exchange/1.0.0")
    pr, pv = external(plan,solar_root,"pv",PV_PATHS,"EN-01","en01/pv-compact-dispatch-exchange/1.0.0")
    need(site_receipt["owner"]=="EN-03" and tr["owner"]=="EN-05"
         and site_receipt["integrated_gate"]["full_service_rows"]==tr["integrated_gate"]["full_service_rows"]==6
         and site["exchange_file_sha256"]==plan["thermal_payload_sha256"]
         and pr["status"]=="PASS" and pr["payload"]["sha256"]==plan["pv_payload_sha256"],
         "verified source receipts and thermal producer-to-site lineage")
    keys = ("step_h","battery_kWh","initial_kWh","terminal_floor_kWh","charge_limit_kW","discharge_limit_kW",
            "charge_efficiency","discharge_efficiency")
    plant = Plant(*(Q(plan["plant"][key]) for key in keys))
    freeze = {"study":plan["study"],"source_hashes":{k:v for k,v in plan.items() if k.endswith("_sha256")},
              "files_sha256":{p:digest(HERE / p) for p in METHOD}}
    return plan,plant,solar_pairs(pv),site_series(site,thermal),freeze


def marker(freeze, pin):
    need(digest(FREEZE)==pin and read(FREEZE)==freeze,"externally pinned grid-cap method")
    return {"study":freeze["study"],"freeze_sha256":pin,"exclusive_first_capture":True}


def recorded(first, pin):
    path = OUT/"study.json"
    need(read(OUT/"first-attempt.json")==first,"exclusive grid-cap capture")
    need(digest(path)==pin,"externally pinned grid-cap result")
    return read(path)


def summary(rows, series):
    output = {}
    for tag in sorted({name for name,_ in series}):
        cases = [row for row in rows if row["forcing"]==tag]
        output[tag] = {}
        for key in BOUNDARIES:
            change = [r["arms"]["treatment"][key]-r["arms"]["baseline"][key] for r in cases]
            output[tag][key] = {
                "treatment_lowers":sum(v<0 for v in change),"unchanged":sum(v==0 for v in change),
                "treatment_raises":sum(v>0 for v in change),
                "change_kW":[min(change),median(change),max(change)],
            }
    return output


def solve(plan, plant, solar, series, pin):
    complete, missing, pairs = solar
    rows = []
    for dates, pv in pairs.items():
        for tag in sorted({name for name,_ in series}):
            arms = {arm:minimum_cap([load-value for load,value in zip(series[tag,arm],pv,strict=True)],plant)
                    for arm in ARMS}
            rows.append({"dates":dates,"forcing":tag,"arms":arms})
    return {"study":plan["study"],"freeze_sha256":pin,"complete_solar_days":len(complete),
            "omitted_missing_positions":missing,"contiguous_pairs":len(pairs),"rows":rows,
            "summary":summary(rows,series)}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=("seal","capture","replay"))
    cli.add_argument("--thermal-root",type=Path,default=OWNER.parent/"demand-flexibility")
    cli.add_argument("--solar-root",type=Path,default=OWNER.parent/"solar-capture")
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    *inputs, freeze = bind(args.thermal_root,args.solar_root)
    if args.action=="seal":
        need(not OUT.exists(),"uncaptured hybrid supply study")
        claim(FREEZE,freeze)
        print(digest(FREEZE))
        return
    first = marker(freeze,args.freeze_sha256)
    if args.action=="capture":
        OUT.mkdir()
        claim(OUT/"first-attempt.json",first)
    else:
        recorded(first,args.study_sha256)
    result = solve(*inputs,args.freeze_sha256)
    path = OUT/"study.json"
    if args.action=="capture":
        claim(path,result)
    else:
        need(path.read_bytes()==encode(result),"byte-identical grid-cap replay")
    print(digest(path))


if __name__ == "__main__":
    main()
