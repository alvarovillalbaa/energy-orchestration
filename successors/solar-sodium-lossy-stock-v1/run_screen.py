"""Screen measured Hakadi discharge windows against verified lossy PV stock."""

import argparse
from fractions import Fraction as Q
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
ROOT = OWNER.parent
PARENT = HERE.with_name("solar-sodium-duration-v1")
RECEIPT = OWNER/"docs/results/2026/12-02/solar-sodium-duration-verification.json"
FREEZE = HERE/"freeze.json"
OUT = HERE/"results"
FILES = ("protocol.json","README.md","run_screen.py","tests/test_screen.py")

sys.path.insert(0,str(PARENT))
import run_duration as parent
from run_duration import amounts, claim, digest, encode, input_record, read, require


def bind(solar_root,storage_root):
    plan = read(HERE/"protocol.json")
    receipt = input_record(OWNER,str(RECEIPT.relative_to(OWNER)),plan["ideal_receipt_sha256"])
    old,ideal,traces,old_freeze = parent.bind(solar_root,storage_root)
    require(receipt["status"]==receipt["replay"]["status"]==receipt["independent_audit"]["status"]=="PASS"
            and receipt["study_sha256"]==digest(PARENT/"results/study.json")
            and receipt["freeze_sha256"]==digest(PARENT/"freeze.json")
            and read(PARENT/"freeze.json")==old_freeze,"pinned passing ideal comparator")
    producer = plan["solar"]
    proof = input_record(solar_root,producer["receipt_path"],producer["receipt_sha256"])
    value = input_record(solar_root,producer["study_path"],producer["study_sha256"])
    require(proof["status"]==proof["independent_audit"]["status"]=="PASS" and proof["byte_identical_replay"]
            and proof["study_sha256"]==proof["independent_audit"]["study_sha256"]==producer["study_sha256"]
            ==proof["files_sha256_from_research_root"]["solar-capture/"+producer["study_path"]]
            and proof["freeze_sha256"]==value["freeze_sha256"] and value["study"]=="en01/pv-slew-lossy-stock/1.0.0"
            and value["scope"]=="frozen_full_preview_export_profiles" and value["topology"]=="above_cap"
            and value["native_interval_s"]==ideal["native_interval_s"]==10
            and value["units"]=={"stock":"Wh","power":"W","native_interval":"s"}
            and len(value["rows"])==proof["independent_audit"]["runs_checked"]==ideal["run_count"]==100
            and set(value["ratings"])==set(plan["charge_ratings"])
            and Q(value["mandatory_AC_discharge_W"])==ideal["converter_W"],"verified solar payload and units")
    charge,discharge = map(Q,(value["charge_efficiency"],value["discharge_efficiency"]))
    de_power = Q(value["terminal_discharge_W"])
    require(charge==discharge==Q(9,10) and de_power*discharge==ideal["converter_W"],"same converter boundary")
    cases = {}
    for k in plan["charge_ratings"]:
        r = value["ratings"][k]
        stock = Q(r["terminal_usable_Wh"])
        opening = [Q(x)/discharge for x in r["common_opening_interval_deliverable_Wh"]]
        require(stock*discharge==Q(r["usable_deliverable_Wh"]) and 0<=opening[0]<=opening[1]<=stock
                and Q(r["AC_charge_W"])<=ideal["converter_W"],"consistent terminal stock and AC charging")
        cases[k] = {"AC_charge_W":Q(r["AC_charge_W"]),"terminal_stock_Wh":stock,
                    "terminal_discharge_W":de_power,"terminal_opening_Wh":opening,
                    "required_duration_minutes":60*stock/de_power}
    require(old["cutoffs_mV"]==plan["cutoffs_mV"] and old["reference_cutoffs_mV"]==plan["reference_cutoffs_mV"],
            "same measured voltage grid and report points")
    old_result = read(PARENT/"results/study.json")
    freeze = {"study":plan["study"],"solar":producer,"ideal_receipt_sha256":plan["ideal_receipt_sha256"],
              "cell_exchange_sha256":old_freeze["storage"]["payload_sha256"],
              "files_sha256":{p:digest(HERE/p) for p in FILES}}
    return plan,cases,traces,old_result["one_c_power_two_c_energy_interval_mV"],freeze


def scale_bounds(stock,power,work,p_floor):
    emin,emax = work
    pmin,pmax = p_floor
    energy = [stock/emax,stock/emin]
    draw = [power/pmax,power/pmin]
    return {"energy_scale":energy,"discharge_scale":draw,
            "joint_scale":[max(a,b) for a,b in zip(energy,draw,strict=True)]}


def screen(plan,cases,traces,old_interval,marker,literal=False):
    output = {}
    for rating,pv in cases.items():
        stock,power = pv["terminal_stock_Wh"],pv["terminal_discharge_W"]
        rows = []
        for trace in traces:
            row = parent.windows(plan,trace,{"converter_W":power,"capacity_Wh":[stock,stock]},literal)
            for entry in trace["windows"]:
                v,w,p,emin,emax,pmin,pmax = amounts(entry)
                if v not in plan["reference_cutoffs_mV"]:
                    continue
                base = row["reference"][str(v)]
                bounds = scale_bounds(stock,power,(emin,emax),(pmin,pmax))
                if literal:
                    # Check scale endpoints by multiplication without using the
                    # size-ranking inequalities in the primary classifier.
                    low,high = bounds["joint_scale"]
                    require(low*emax>=stock and low*pmax>=power and (low*emax==stock or low*pmax==power)
                            and high*emin>=stock and high*pmin>=power and (high*emin==stock or high*pmin==power),
                            "independent endpoint scaling equalities")
                base.update(bounds | {"nominal_joint_scale":max(stock/w,power/p)})
            rows.append(row)
        by_rate = {str(c):parent.common([r for r in rows if r["rate_label_C"]==c]) for c in (1,2)}
        lo = by_rate["2"]["cutoff_sensitivity"]["energy_from_mV"]
        hi = by_rate["1"]["cutoff_sensitivity"]["power_through_mV"]
        output[rating] = {"system":pv,"traces":rows,"by_rate":by_rate,
                          "one_c_power_two_c_energy_interval_mV":[lo,hi]
                          if lo is not None and hi is not None and lo<=hi else None}
    return marker | {"units":{"cutoff":"mV","stock":"Wh","power":"W","duration":"min","scale":"dimensionless"},
                     "ideal_interval_mV":old_interval,"ratings":output}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=("seal","capture","replay","audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    cli.add_argument("--solar-root",type=Path,default=ROOT/"solar-capture")
    cli.add_argument("--storage-root",type=Path,default=ROOT/"storage-density")
    args = cli.parse_args()
    plan,cases,traces,old,freeze = bind(args.solar_root,args.storage_root)
    if args.action=="seal":
        require(not OUT.exists(),"fresh lossy cell screen")
        claim(FREEZE,freeze)
        print(digest(FREEZE))
        return
    require(digest(FREEZE)==args.freeze_sha256 and read(FREEZE)==freeze,"pinned lossy cell screen")
    marker = {"study":plan["study"],"freeze_sha256":args.freeze_sha256,
              "solar_study_sha256":freeze["solar"]["study_sha256"],"cell_exchange_sha256":freeze["cell_exchange_sha256"]}
    first,study = OUT/"first-attempt.json",OUT/"study.json"
    if args.action=="capture":
        OUT.mkdir()
        claim(first,marker)
    else:
        require(read(first)==marker and digest(study)==args.study_sha256,"pinned first lossy screen capture")
    result = screen(plan,cases,traces,old,marker,literal=args.action=="audit")
    if args.action=="capture":
        claim(study,result)
    else:
        require(study.read_bytes()==encode(result),"same terminal sizing and voltage crossover")
    print(encode({"status":"PASS","study_sha256":digest(study),"action":args.action,
                  "window_classifications":sum(r["windows_checked"] for k in result["ratings"].values() for r in k["traces"]),
                  "charge_ratings":len(cases)}).decode(),end="")


if __name__=="__main__":
    main()
