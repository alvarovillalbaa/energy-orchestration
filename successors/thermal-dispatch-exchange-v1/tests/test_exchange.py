from copy import deepcopy
from datetime import datetime,timedelta,timezone
from itertools import product
import json
import unittest
from pathlib import Path
from unittest.mock import patch
import tempfile
import subprocess
import sys
import hashlib
import dispatch

from energy_orchestration.model import Frame,Scenario,INITIAL,STEP
from energy_orchestration.physics import candidates,metrics
from energy_orchestration.simulator import Simulator
from dispatch import HERE,digest,compare,validate_exchange,exact_plan,run_row,strict_json


def admitted_arithmetic_fixture():
    """Interface fixture from an assumed admission, not a physical observation.

    Identical flat1.47kW thermal programs give an exact zero paired contrast.
    The separate EN-05 tests verify the2.5kW/COP2 thermal arithmetic.
    """
    start=datetime(2026,1,1,tzinfo=timezone.utc);stamp=lambda t:t.isoformat().replace("+00:00","Z")
    protocol=json.loads((HERE/"protocol.json").read_text());offers=[];programs=[]
    intervals=[{"start_utc":stamp(start+timedelta(hours=i)),"end_utc":stamp(start+timedelta(hours=i+1))} for i in range(48)]
    for case in protocol["registered_scenarios"]:
        response={"valid":True,"complete":True,"trace":[{"electrical_kw":1.47,"temperature_c":20.} for _ in range(48)]}
        actions=[{"observation_id":r["start_utc"],"end_utc":r["end_utc"],"heat_kw":2.5,"cool_kw":0.,"backup_kw":0.,"charge_kw":0.,"discharge_kw":0.,"flow_kg_s":2.5/(4.18*5),"supply_c":35.} for r in intervals]
        for arm in ("baseline","treatment","pointwise-off"):
            programs.append({"scenario_id":case,"arm_id":arm,"actions":deepcopy(actions),"actions_sha256":digest(actions),"response":deepcopy(response)})
        offer={"scenario_id":case,"physical_asset_id":"one-invented-plant","control_variable":"thermal","control_owner":"EN-04",
               "plant_configuration_sha256":"1"*64,"issued_at":stamp(start),"selection_deadline":stamp(start+timedelta(seconds=60)),
               "event_start_utc":stamp(start+timedelta(hours=18)),"event_end_utc":stamp(start+timedelta(hours=20)),"recovery_end_utc":stamp(start+timedelta(hours=44)),"valid_until_utc":stamp(start+timedelta(hours=48)),
               "units":{"power":"kW","electrical_energy":"kWh","thermal_energy":"kWh_th","temperature":"degC","time":"UTC"},
               "time_intervals":deepcopy(intervals),"tariffs_eur_kwh":[.12 if i%24<7 else .36 if 16<=i%24<22 else .22 for i in range(48)],
               "profiles_kw":{"baseline":[1.47]*48,"treatment":[1.47]*48},"trajectory_ids":{"baseline":digest(response),"treatment":digest(response)},"signed_recovery_kwh":0.}
        offer["offer_id"]=digest(offer);offers.append(offer)
    exchange={"schema":"en05-thermal-offer-exchange/1.0.0","offers":offers,"programs":programs,"empirical_validation":False}
    exchange["artifact_id"]=digest(exchange)
    return exchange,protocol


def reseal(value):
    for offer in value["offers"]:offer["offer_id"]=digest({k:v for k,v in offer.items() if k!="offer_id"})
    value["artifact_id"]=digest({k:v for k,v in value.items() if k!="artifact_id"})


class ExchangeTests(unittest.TestCase):
    def test_cli_late_logical_selection_refuses_without_output(self):
        value,_=admitted_arithmetic_fixture()
        with tempfile.TemporaryDirectory(prefix="thermal-late-selection-") as directory:
            path=Path(directory)/"offers.json";out=Path(directory)/"result.json"
            raw=json.dumps(value,sort_keys=True).encode();path.write_bytes(raw)
            run=subprocess.run([sys.executable,str(HERE/"dispatch.py"),"--offers",str(path),"--expected-sha256",hashlib.sha256(raw).hexdigest(),"--decision-time","2026-01-01T00:02:00Z","--out",str(out)],capture_output=True,text=True)
            self.assertNotEqual(run.returncode,0)
            self.assertIn("offer not available before selection deadline",run.stderr)
            self.assertFalse(out.exists())

    def test_loaded_dispatch_source_drift_refuses(self):
        value,p=admitted_arithmetic_fixture();read=Path.read_bytes;target=Path(dispatch.__file__).resolve()
        def changed(path):return b"edited after import" if path.resolve()==target else read(path)
        with patch.object(Path,"read_bytes",changed),self.assertRaises(ValueError):compare(value,digest(value),value["offers"][0]["issued_at"],p)

    def test_finite_planner_matches_exhaustive_exact_terminal_paths(self):
        frames=(Frame(1.5,2.,0.,.12,.05,4.),Frame(2.,0.,0.,.36,.05,4.),Frame(1.,0.,0.,.12,.05,4.))
        plan=exact_plan(frames);state=INITIAL;cost=0.
        for index,frame in enumerate(frames):
            action=plan[index][state];cost+=metrics(frame,action)["objective"];state=action.next_state
        exact=[]
        def paths(index,state,total):
            if index==len(frames):
                if state==INITIAL:exact.append(total)
                return
            for action in candidates(frames[index],state):paths(index+1,action.next_state,total+metrics(frames[index],action)["objective"])
        paths(0,INITIAL,0.)
        self.assertEqual(state,INITIAL);self.assertAlmostEqual(cost,min(exact),places=12)

    def test_midnight_inventory_is_carried_and_never_reset(self):
        frames=tuple(Frame(2.,0.,0.,.1 if i<96 else .4,.05,4.) for i in range(192))
        start="2026-01-01T00:00:00Z";simulator=Simulator(Scenario("development-price-step",start,frames,frames,start,"scheduled"))
        plan=exact_plan(frames)
        for index in range(192):simulator.step(str(index),simulator.observe(),plan[index][simulator.state])
        boundary=simulator.ledger[95]["state_after"]
        self.assertNotEqual(boundary,INITIAL)
        self.assertEqual(simulator.ledger[96]["state_before"],boundary)
        self.assertEqual(simulator.state,INITIAL)

    def test_identical_thermal_arms_have_zero_eligible_grid_contrast(self):
        value,p=admitted_arithmetic_fixture();before=deepcopy(value)
        result=compare(value,digest(value),value["offers"][0]["issued_at"],p)
        self.assertEqual(len(result["rows"]),12)
        eligible=[r for r in result["paired_comparisons"] if r["eligible_matched_service"]]
        self.assertTrue(eligible)
        self.assertTrue(all(r["event_grid_peak_reduction_kw"]==0. for r in eligible))
        self.assertEqual(value,before)

    def test_hourly_hold_preserves_energy_and_no_intermediate_thermal_claim(self):
        value,p=admitted_arithmetic_fixture();offer=value["offers"][0];program=value["programs"][0]
        result=run_row(offer,program,4.,p)
        self.assertAlmostEqual(result["thermal_electrical_kwh"],48*1.47,places=10)
        self.assertEqual(result["attempted_slots"],192)
        self.assertIsNone(result["ledger"][0]["nominal_thermal_endpoint_c_if_fully_supplied"])
        self.assertEqual(result["ledger"][3]["nominal_thermal_endpoint_c_if_fully_supplied"],20.)

    def test_bus_shortfall_withholds_thermal_service_even_if_producer_admitted(self):
        value,p=admitted_arithmetic_fixture();result=run_row(value["offers"][0],value["programs"][0],.1,p)
        self.assertFalse(result["bus_full_supply"])
        self.assertFalse(result["integrated_service_valid"])
        self.assertIn("not established",result["thermal_service_claim"])

    def test_registered_hash_deadline_and_case_denominator_refuse(self):
        value,p=admitted_arithmetic_fixture();time=value["offers"][0]["issued_at"]
        with self.assertRaises(ValueError):validate_exchange(value,"0"*64,time,p)
        with self.assertRaises(ValueError):validate_exchange(value,digest(value),"2026-01-01T00:02:00Z",p)
        value["programs"].pop();reseal(value)
        with self.assertRaises(ValueError):validate_exchange(value,digest(value),time,p)

    def test_rehashed_unit_clock_ownership_event_and_setpoint_poison_cases(self):
        for mutate in (lambda v:v["offers"][0]["units"].update(power="W"),
                       lambda v:v["offers"][0]["time_intervals"][1].update(start_utc="2026-01-01T03:00:00Z"),
                       lambda v:v["offers"][1].update(physical_asset_id="another-plant"),
                       lambda v:v["offers"][0].update(recovery_end_utc="2026-01-02T00:00:00Z"),
                       lambda v:v["programs"][0]["actions"][0].update(observation_id="foreign")):
            value,p=admitted_arithmetic_fixture();mutate(value);reseal(value)
            with self.assertRaises(ValueError):validate_exchange(value,digest(value),value["offers"][0]["issued_at"],p)

    def test_payload_json_is_unambiguous_and_finite(self):
        for raw in ('{"a":1,"a":2}','{"a":NaN}','{"a":1e999}'):
            with self.assertRaises(ValueError):strict_json(raw)


if __name__=="__main__":unittest.main()
