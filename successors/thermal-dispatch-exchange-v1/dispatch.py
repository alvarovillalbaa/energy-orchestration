"""Consume immutable whole thermal trajectories in a continuous48h site episode."""
import argparse
from dataclasses import asdict
from datetime import datetime, timedelta, timezone
import hashlib
import json
import math
from pathlib import Path
import re

import energy_orchestration

from energy_orchestration.model import Frame, Scenario, INITIAL, STATES, STEP, DT
from energy_orchestration.physics import candidates, metrics, validate
from energy_orchestration.simulator import Simulator

VERSION="en03-thermal-dispatch-exchange/1.0.0"
SOURCE="en05-thermal-offer-exchange/1.0.0"
HERE=Path(__file__).resolve().parent
OWNER=HERE.parents[1]
BASELINE_SHA256="f9b0d318349a474737a38991e6129aa92770040b953362a6265bc062966fccaa"
LOADED_SHA256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()


def implementation():
    if hashlib.sha256(Path(__file__).read_bytes()).hexdigest()!=LOADED_SHA256:raise ValueError("loaded thermal-dispatch source changed")
    return LOADED_SHA256


def canonical(value):
    return json.dumps(value,sort_keys=True,separators=(",",":"),allow_nan=False).encode()


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def strict_json(raw):
    def pairs(items):
        result={}
        for key,value in items:
            if key in result:raise ValueError("duplicate JSON field")
            result[key]=value
        return result
    value=json.loads(raw,object_pairs_hook=pairs);canonical(value)
    return value


def original_binding():
    require(Path(energy_orchestration.__file__).resolve().parent==OWNER/"src/energy_orchestration","unsupported original import")
    raw=(HERE/"baseline.json").read_bytes()
    require(hashlib.sha256(raw).hexdigest()==BASELINE_SHA256,"original source binding changed")
    baseline=json.loads(raw);files=baseline["files"]
    for name,expected in files.items():require(hashlib.sha256((OWNER/name).read_bytes()).hexdigest()==expected,"original dispatch source changed")
    require(hashlib.sha256((OWNER/"experiments/freeze.json").read_bytes()).hexdigest()==baseline["historical_freeze_sha256"],"historical freeze changed")
    require(hashlib.sha256((OWNER/"experiments/frozen-source.tar.gz").read_bytes()).hexdigest()==baseline["historical_source_archive_sha256"],"historical source archive changed")
    return files


def require(value,message):
    if not value:raise ValueError(message)


def utc(value):
    require(isinstance(value,str) and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z",value),"canonical second UTC required")
    parsed=datetime.fromisoformat(value.replace("Z","+00:00"))
    require(parsed.utcoffset().total_seconds()==0,"UTC required")
    return parsed


def exact_plan(frames):
    """Original finite action/objective model, explicit identical terminal stock."""
    tail=[0. if state==INITIAL else math.inf for state in range(STATES)]
    policy=[]
    for frame in reversed(frames):
        choices={};costs=[]
        for state in range(STATES):
            options=[(metrics(frame,a)["objective"]+tail[a.next_state],a.next_state,a) for a in candidates(frame,state)]
            best=min(options,key=lambda item:(item[0],item[1])) if options else (math.inf,None,None)
            costs.append(best[0]);choices[state]=best[2] if math.isfinite(best[0]) else None
        policy.append(choices);tail=costs
    return list(reversed(policy))


def validate_exchange(exchange,expected_sha256,decision_time,protocol):
    require(digest(exchange)==expected_sha256,"registered exchange payload changed")
    require(exchange["schema"]==SOURCE and exchange["artifact_id"]==digest({k:v for k,v in exchange.items() if k!="artifact_id"}),"exchange identity")
    require(exchange["empirical_validation"] is False,"unsupported empirical promotion")
    require([o["scenario_id"] for o in exchange["offers"]]==protocol["registered_scenarios"],"registered case coverage")
    require(len(exchange["programs"])==len(exchange["offers"])*3,"program denominator")
    identities=[(p["scenario_id"],p["arm_id"]) for p in exchange["programs"]]
    require(set(identities)=={(case,arm) for case in protocol["registered_scenarios"] for arm in ("baseline","treatment","pointwise-off")} and len(identities)==len(set(identities)),"registered unique programs")
    physical=set();configs=set()
    for offer in exchange["offers"]:
        require(offer["offer_id"]==digest({k:v for k,v in offer.items() if k!="offer_id"}),"offer identity")
        require(utc(offer["issued_at"])<=utc(decision_time)<=utc(offer["selection_deadline"]),"offer not available before selection deadline")
        require(offer["units"]=={"power":"kW","electrical_energy":"kWh","thermal_energy":"kWh_th","temperature":"degC","time":"UTC"},"exchange units")
        require(len(offer["time_intervals"])==48 and len(offer["tariffs_eur_kwh"])==48,"complete48h obligation")
        start=utc(offer["issued_at"])
        require(utc(offer["selection_deadline"])==start+timedelta(seconds=protocol["selection_deadline_s"]),"selection deadline changed")
        require(utc(offer["event_start_utc"])==start+timedelta(hours=protocol["event_hours"][0]) and utc(offer["event_end_utc"])==start+timedelta(hours=protocol["event_hours"][1]) and utc(offer["recovery_end_utc"])==start+timedelta(hours=protocol["recovery_end_hour"]),"event/recovery changed")
        for index,row in enumerate(offer["time_intervals"]):
            require(utc(row["start_utc"])==start+timedelta(hours=index) and utc(row["end_utc"])==start+timedelta(hours=index+1),"no time interpolation or gaps")
        require(utc(offer["valid_until_utc"])==start+timedelta(hours=48),"truncated recovery horizon")
        physical.add((offer["physical_asset_id"],offer["control_variable"],offer["control_owner"]));configs.add(offer["plant_configuration_sha256"])
        for arm in protocol["thermal_arms"]:
            program=next((p for p in exchange["programs"] if p["scenario_id"]==offer["scenario_id"] and p["arm_id"]==arm),None)
            require(program is not None and program["actions_sha256"]==digest(program["actions"]),"dispatched setpoint binding")
            require(len(program["actions"])==48 and all(a["observation_id"]==row["start_utc"] and a["end_utc"]==row["end_utc"] for a,row in zip(program["actions"],offer["time_intervals"])),"causal setpoint intervals")
            require(offer["trajectory_ids"][arm]==digest(program["response"]),"thermal response binding")
            require(offer["profiles_kw"][arm]==[r["electrical_kw"] for r in program["response"]["trace"]],"thermal power/response mismatch")
    require(len(physical)==len(configs)==1,"physicalplant/ownership changed across scenarios")


def run_row(offer,program,grid,protocol):
    arm=program["arm_id"];powers=offer["profiles_kw"][arm]
    result={"scenario_id":offer["scenario_id"],"thermal_arm":arm,"grid_limit_kw":grid,"physical_asset_id":offer["physical_asset_id"],
            "scheduled_slots":192,"attempted_slots":0,"thermal_trajectory_id":offer["trajectory_ids"][arm],
            "thermal_actions_sha256":program["actions_sha256"],"thermal_response":{k:v for k,v in program["response"].items() if k!="trace"}}
    if len(powers)!=48 or not program["response"]["complete"]:
        return {**result,"integrated_service_valid":False,"failure":"incomplete thermal response","ledger":[]}
    frames=[]
    for index in range(192):
        elapsed=index*.25;hour=elapsed%24;thermal=powers[index//4]
        require(type(thermal) in (int,float) and math.isfinite(thermal) and thermal>=0,"nonfinite/negative thermal power")
        base=1.8+.6*math.sin((hour-6)*math.pi/12);pv=3.2*max(0.,math.sin((hour-6)*math.pi/12));wind=.7+.4*math.sin(1.7*elapsed)
        price=offer["tariffs_eur_kwh"][index//4]
        frames.append(Frame(base+thermal,pv,wind,price,min(.05,price-.02),grid))
    scenario=Scenario(offer["scenario_id"]+"-"+arm+"-grid"+str(grid),offer["issued_at"],tuple(frames),tuple(frames),offer["issued_at"],"known-invented-scheduled-input")
    simulator=Simulator(scenario);plan=exact_plan(tuple(frames));ledger=[];physical_supply=True
    for index in range(192):
        observation=simulator.observe();action=plan[index][simulator.state]
        if action is None:
            result.update(failure="no finite-state plan",integrated_service_valid=False,ledger=ledger,attempted_slots=index)
            return result
        require(not validate(frames[index],simulator.state,action,final=index==191),"independent bus validation failure")
        execution=simulator.step("thermal-exchange-"+str(index),observation,action)
        unmet=execution["metrics"]["unmet_critical_kwh"]+execution["metrics"]["unmet_other_kwh"]
        physical_supply=physical_supply and unmet<=protocol["tolerances"]["energy_kwh"]
        hour=index//4
        ledger.append({"slot":index,"start_utc":observation.observed_at,"thermal_hour":hour,
                       "frame":asdict(frames[index]),
                       "thermal_command":program["actions"][hour],"thermal_command_held_until_utc":offer["time_intervals"][hour]["end_utc"],
                       "thermal_requested_kw":powers[hour],"total_requested_kw":frames[index].load,
                       "state_before_kwh":execution["state_before"]*STEP,"state_after_kwh":execution["state_after"]*STEP,
                       "action":execution["executed_action"],"metrics":execution["metrics"],
                       "thermal_full_supply_still_established":physical_supply,
                       "nominal_thermal_endpoint_c_if_fully_supplied":program["response"]["trace"][hour]["temperature_c"] if index%4==3 else None})
    score=simulator.score();tol=protocol["tolerances"]
    thermal_quarter_energy=sum(r["thermal_requested_kw"]*DT for r in ledger)
    require(abs(thermal_quarter_energy-sum(powers))<=tol["energy_kwh"],"hour/quarter energy mismatch")
    require(all(abs(r["metrics"]["abs_balance_kwh"])<=tol["energy_kwh"] for r in ledger),"site conservation")
    boundary=ledger[96]["state_before_kwh"]
    require(boundary==ledger[95]["state_after_kwh"],"midnight battery reset")
    terminal_ok=abs(score["terminal_state_kwh"]-INITIAL*STEP)<=tol["battery_terminal_kwh"]
    complete_thermal=program["response"]["valid"]
    a,b=protocol["event_hours"];z=protocol["recovery_end_hour"]
    result.update(attempted_slots=192,ledger=ledger,score=score,thermal_electrical_kwh=thermal_quarter_energy,
                  event_import_peak_kw=max(r["action"]["imported"] for r in ledger[a*4:b*4]),
                  recovery_import_kwh=sum(r["metrics"]["imported_kwh"] for r in ledger[b*4:z*4]),
                  whole_horizon_import_peak_kw=max(r["action"]["imported"] for r in ledger),
                  midnight_battery_kwh=boundary,terminal_inventory_valid=terminal_ok,
                  bus_full_supply=physical_supply,integrated_service_valid=complete_thermal and physical_supply and terminal_ok,
                  thermal_service_claim="original model response conditional on complete bus delivery" if physical_supply else "not established after unserved electricity; nominal temperature is not actual service",
                  failure=None if complete_thermal and physical_supply and terminal_ok else "thermal, electrical delivery or terminal gate failed")
    return result


def compare(exchange,expected_sha256,decision_time,protocol):
    source_hash=implementation();source=original_binding()
    validate_exchange(exchange,expected_sha256,decision_time,protocol)
    rows=[];pairs=[]
    for offer in exchange["offers"]:
        for grid in protocol["grid_limits_kw"]:
            paired=[]
            for arm in protocol["thermal_arms"]:
                program=next(p for p in exchange["programs"] if p["scenario_id"]==offer["scenario_id"] and p["arm_id"]==arm)
                result=run_row(offer,program,grid,protocol);rows.append(result);paired.append(result)
            baseline,treatment=paired;eligible=all(r["integrated_service_valid"] for r in paired)
            pairs.append({"scenario_id":offer["scenario_id"],"grid_limit_kw":grid,"eligible_matched_service":eligible,
                          "event_grid_peak_reduction_kw":baseline["event_import_peak_kw"]-treatment["event_import_peak_kw"] if eligible else None,
                          "signed_thermal_rebound_kwh":offer["signed_recovery_kwh"],
                          "signed_grid_recovery_difference_kwh":treatment["recovery_import_kwh"]-baseline["recovery_import_kwh"] if eligible else None,
                          "full_horizon_grid_import_reduction_kwh":baseline["score"]["imported_kwh"]-treatment["score"]["imported_kwh"] if eligible else None})
    require(len(rows)==12,"registered row denominator")
    result={"schema":VERSION,"protocol":protocol,"exchange_canonical_sha256":expected_sha256,"exchange_artifact_id":exchange["artifact_id"],
            "selection_time":decision_time,"selection_time_semantics":"Caller-supplied logical replay clock, not current-calendar operating authorization",
            "information_set":protocol["information_set"],"rows":rows,"paired_comparisons":pairs,
            "scheduled_rows":12,"completed_rows":sum(r["attempted_slots"]==192 for r in rows),
            "integrated_service_valid_rows":sum(r["integrated_service_valid"] for r in rows),"empirical_validation":False,
            "source_sha256":source_hash,"model_limits":protocol["uncertainty"]}
    result["original_source_binding"]=source
    result["artifact_id"]=digest(result);return result


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument("--offers",type=Path,required=True);parser.add_argument("--expected-sha256",required=True);parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--decision-time",required=True,help="Explicit logical simulated selection time; not calendar operating authorization")
    args=parser.parse_args();manifest=args.out.with_name(args.out.name+".artifact.json")
    require(not args.out.exists() and not manifest.exists(),"refusing evidence overwrite")
    require(args.offers.stat().st_size<=2_000_000,"offer input size")
    raw=args.offers.read_bytes();require(len(raw)<=2_000_000 and hashlib.sha256(raw).hexdigest()==args.expected_sha256,"offer input hash/size")
    exchange=strict_json(raw);protocol=strict_json((HERE/"protocol.json").read_bytes())
    implementation();validate_exchange(exchange,digest(exchange),args.decision_time,protocol)
    freeze=json.loads((HERE/"freeze.json").read_text())
    for name,expected in freeze["files"].items():require(hashlib.sha256((HERE/name).read_bytes()).hexdigest()==expected,"frozen dispatch changed")
    require(digest(exchange["producer_protocol"])==freeze["registered_producer_protocol_canonical_sha256"],"unregistered thermal protocol")
    result=compare(exchange,digest(exchange),args.decision_time,protocol)
    result["exchange_file_sha256"]=args.expected_sha256
    result["artifact_id"]=digest({k:v for k,v in result.items() if k!="artifact_id"})
    args.out.parent.mkdir(parents=True,exist_ok=True)
    with args.out.open("xb") as stream:stream.write(canonical(result)+b"\n")
    record={"schema_version":"0.1.0","artifact_id":"EN-03:"+result["artifact_id"],"project_id":"EN-03","artifact_type":"CoupledThermalDispatchComparison",
            "producer_version":VERSION,"payload_path":args.out.name,"payload_sha256":hashlib.sha256(args.out.read_bytes()).hexdigest(),"payload_schema":VERSION,"evidence_class":"simulated",
            "units":{"power":"kW","electrical_energy":"kWh","time":"UTC"},
            "provenance":{"source_refs":[result["exchange_artifact_id"]],"created_at":datetime.now(timezone.utc).isoformat().replace("+00:00","Z"),"producer_revision":result["source_sha256"],"parent_artifact_ids":["EN-05:"+result["exchange_artifact_id"]]},
            "limitations":["Known invented scheduled inputs and a fixed finite battery lattice; no empirical forecast or continuous-plant optimum.","Any unserved electricity invalidates the nominal thermal-service claim; no partial-power response is fabricated."]}
    with manifest.open("xb") as stream:stream.write(canonical(record)+b"\n")
    print(json.dumps({"artifact_id":result["artifact_id"],"rows":len(result["rows"]),"integrated_service_valid_rows":result["integrated_service_valid_rows"]}))


if __name__=="__main__":main()
