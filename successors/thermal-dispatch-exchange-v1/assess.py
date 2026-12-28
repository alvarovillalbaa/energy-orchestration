"""Read-only chain checks, independent bus balances and deterministic replay."""
import argparse
from decimal import Decimal,Context,localcontext,ROUND_HALF_EVEN,InvalidOperation,DivisionByZero,Overflow
import hashlib
import json
from pathlib import Path

from research_contracts import validate
from dispatch import compare,strict_json,digest,canonical
LOADED_SHA256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()


def check(producer_path,offer_path,comparison_path):
    if not __debug__:raise ValueError("Verification requires assertions enabled")
    if hashlib.sha256(Path(__file__).read_bytes()).hexdigest()!=LOADED_SHA256:raise ValueError("loaded exchange verifier changed")
    paths=[producer_path,offer_path,comparison_path]
    for path in paths:
        if path.stat().st_size>12_000_000:raise ValueError("bounded exchange file size exceeded")
    producer,offers,result=[strict_json(path.read_bytes()) for path in paths]
    file_hashes={label:hashlib.sha256(path.read_bytes()).hexdigest() for label,path in zip(("producer","offers","comparison"),paths)}
    assert offers["producer_file_sha256"]==file_hashes["producer"]
    assert offers["producer_artifact_id"]==producer["artifact_id"]
    assert result["exchange_file_sha256"]==file_hashes["offers"]
    assert result["exchange_artifact_id"]==offers["artifact_id"]
    envelopes=[]
    for path in paths:
        record=strict_json(path.with_name(path.name+".artifact.json").read_bytes())
        assert record["payload_path"]==path.name,"artifact must bind the selected bounded payload"
        assert not validate(record,"artifact",root=path.parent)
        assert record["payload_sha256"]==hashlib.sha256(path.read_bytes()).hexdigest()
        envelopes.append(record)
    assert envelopes[1]["provenance"]["parent_artifact_ids"]==[envelopes[0]["artifact_id"]]
    assert envelopes[2]["provenance"]["parent_artifact_ids"]==[envelopes[1]["artifact_id"]]
    maximum_bus=maximum_battery=maximum_global=Decimal(0);checked=0
    b=result["protocol"]["battery_parameters"]
    with localcontext(Context(prec=50,rounding=ROUND_HALF_EVEN,Emin=-999999,Emax=999999,capitals=1,clamp=0,flags=[],traps=[InvalidOperation,DivisionByZero,Overflow])):
        d=lambda value:Decimal(str(value));dt=Decimal(1)/4
        for row in result["rows"]:
            if row["attempted_slots"]!=192:
                assert not row["integrated_service_valid"]
                continue
            ledger=row["ledger"];assert len(ledger)==192
            offer=next(o for o in offers["offers"] if o["scenario_id"]==row["scenario_id"])
            program=next(p for p in offers["programs"] if p["scenario_id"]==row["scenario_id"] and p["arm_id"]==row["thermal_arm"])
            prior=d(b["initial_kwh"]);total_delta=Decimal(0)
            for index,entry in enumerate(ledger):
                action,frame=entry["action"],entry["frame"]
                assert d(entry["state_before_kwh"])==prior
                assert entry["thermal_command"]==program["actions"][index//4]
                assert entry["thermal_requested_kw"]==offer["profiles_kw"][row["thermal_arm"]][index//4]
                bus=(d(frame["pv"])+d(frame["wind"])+d(action["imported"])+d(action["discharge"])-d(action["served_critical"])-d(action["served_other"])-d(action["charge"])-d(action["exported"])-d(action["curtailed"]))*dt
                delta=dt*(d(b["eta_charge"])*d(action["charge"])-d(action["discharge"])/d(b["eta_discharge"]))
                maximum_bus=max(maximum_bus,abs(bus));maximum_battery=max(maximum_battery,abs(d(entry["state_after_kwh"])-prior-delta))
                prior=d(entry["state_after_kwh"]);total_delta+=delta;checked+=1
            maximum_global=max(maximum_global,abs(prior-d(b["initial_kwh"])-total_delta))
            assert abs(prior-d(b["terminal_kwh"]))<=d(result["protocol"]["tolerances"]["battery_terminal_kwh"])
            assert ledger[95]["state_after_kwh"]==ledger[96]["state_before_kwh"]
            if not row["bus_full_supply"]:assert not row["integrated_service_valid"]
        assert max(maximum_bus,maximum_battery,maximum_global)<Decimal("1e-8")
    replay=compare(offers,digest(offers),result["selection_time"],result["protocol"])
    replay["exchange_file_sha256"]=file_hashes["offers"]
    replay["artifact_id"]=digest({k:v for k,v in replay.items() if k!="artifact_id"})
    assert replay==result,"full deterministic dispatch replay differs"
    return {"file_sha256":file_hashes,"fnd01_artifacts":len(envelopes),"independent_decimal_bus_slots":checked,
            "maximum_bus_residual_kwh":float(maximum_bus),"maximum_battery_step_residual_kwh":float(maximum_battery),
            "maximum_battery_horizon_residual_kwh":float(maximum_global),"dispatch_replay_exact":True,
            "scheduled_rows":result["scheduled_rows"],"completed_rows":result["completed_rows"],"service_valid_rows":result["integrated_service_valid_rows"],
            "paired_results":result["paired_comparisons"],"source_sha256":LOADED_SHA256,
            "empirical_validation":False,"independent_physical_specimens":0}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ("producer","offers","comparison"):parser.add_argument("--"+name,type=Path,required=True)
    parser.add_argument("--out",type=Path)
    args=parser.parse_args()
    if args.out and args.out.exists():parser.error("Refusing to overwrite exchange verification")
    result=check(args.producer,args.offers,args.comparison)
    if args.out:
        args.out.parent.mkdir(parents=True,exist_ok=True)
        with args.out.open("xb") as stream:stream.write(canonical(result)+b"\n")
    print(json.dumps(result,sort_keys=True))


if __name__=="__main__":main()
