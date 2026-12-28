"""Representation-only manufactured handoffs; not producer physics/main data."""

from copy import deepcopy
from datetime import datetime, timedelta, timezone
import unittest
from unittest.mock import patch

import optimizer as model


def manufactured_gate():
    """A patched test contract cannot pass the real fixed input-contract file."""
    start = datetime(2026, 1, 1, tzinfo=timezone.utc)
    stamp = lambda value: value.isoformat().replace("+00:00", "Z")
    units = {"power": "kW", "electrical_energy": "kWh", "thermal_energy": "kWh_th",
             "temperature": "degC", "flow": "kg/s", "time": "UTC"}
    producer = {"source_binding": {"manufactured": True}, "producer_protocol_sha256": "0" * 64,
                "producer_schema": "manufactured-source", "start_utc": stamp(start),
                "path_requirements": {"manufactured": True}, "case_order": ["toy-a", "toy-b", "toy-c"],
                "cases": {}, "physical_asset_id": "toy", "control_owner": "toy", "control_variable": "toy"}
    cases = []
    for name in producer["case_order"]:
        rows, hours = [], []
        for index in range(48):
            row = {"start_utc": stamp(start + timedelta(hours=index)), "end_utc": stamp(start + timedelta(hours=index + 1)),
                   "forecast_issued_utc": stamp(start), "outdoor_c": 5., "internal_kw": 1., "price_eur_kwh": .2}
            rows.append(row)
            edges = []
            for before in range(7):
                for after in range(7):
                    edge = {"source_state": before, "target_state": after, "valid": True, "electrical_kw": 1.}
                    edge["edge_id"] = model.digest(edge)
                    edges.append(edge)
            hours.append({**row, "hour_index": index, "edges": edges})
        plant = {"fixture": "representation-only"}
        scenario = {"scenario_id": name, "intervals": rows}
        bound = {"plant_configuration_sha256": model.digest(plant), "scenario_sha256": model.digest(scenario),
                 "forcing_sha256": model.digest(rows)}
        producer["cases"][name] = bound
        cases.append({"scenario_id": name, "plant": plant, "scenario": scenario,
                      "plant_configuration_sha256": bound["plant_configuration_sha256"],
                      "forcing_sha256": bound["forcing_sha256"], "hours": hours,
                      "physical_asset_id": "toy", "control_owner": "toy", "control_variable": "toy"})
    contract = {"admission_schema": "manufactured-admission", "admission_implementation_sha256": "0" * 64,
                "admission_source_contract_sha256": "1" * 64, "producer_contract": producer, "units": units}
    value = {"schema": contract["admission_schema"], "implementation_sha256": "0" * 64,
             "source_contract_sha256": "1" * 64, "producer_source_binding": producer["source_binding"],
             "producer_protocol_sha256": producer["producer_protocol_sha256"], "producer_schema": producer["producer_schema"],
             "units": units, "evidence_class": "simulated", "empirical_validation": False, "control_authority": "none",
             "complete_delivery_requirements": producer["path_requirements"], "admitted": True,
             "admission_status": "admitted", "issues": [], "cases": cases,
             "counts": {"scheduled_cases": 3, "scheduled_hours": 144, "scheduled_edges": 7056,
                        "verified_hours": 144, "verified_edges": 7056, "valid_edges": 7056, "refused_edges": 0}}
    value["admission_id"] = model.digest(value)
    return contract, value


class AdmissionGateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.contract, cls.value = manufactured_gate()

    def test_exact_raw_canonical_seal_and_explicit_logical_clock(self):
        raw = model.canonical(self.value) + b"\n"
        with patch.object(model, "input_contract", return_value=self.contract):
            seal = model.register_input(raw)
            loaded = model.load_input(raw, seal, model.digest(seal), "2026-01-01T00:00:30Z")
            self.assertEqual(loaded, self.value)
            with self.assertRaisesRegex(ValueError, "raw/canonical"):
                model.load_input(raw + b"\n", seal, model.digest(seal), "2026-01-01T00:00:30Z")
            with self.assertRaisesRegex(ValueError, "logical selection"):
                model.load_input(raw, seal, model.digest(seal), "2026-01-01T00:02:00Z")
            with self.assertRaisesRegex(ValueError, "trusted input-seal"):
                model.load_input(raw, seal, "0" * 64, "2026-01-01T00:00:30Z")

    def test_rehashing_cannot_override_fixed_source_contract(self):
        value = deepcopy(self.value)
        value["implementation_sha256"] = "2" * 64
        value["admission_id"] = model.digest({k: v for k, v in value.items() if k != "admission_id"})
        with patch.object(model, "input_contract", return_value=self.contract), self.assertRaisesRegex(ValueError, "unregistered"):
            model.register_input(model.canonical(value))

    def test_all_refusals_and_complete_order_remain_in_the_graph(self):
        for mutate in (lambda v: v["cases"][0]["hours"][0]["edges"].pop(),
                       lambda v: v["cases"].reverse(),
                       lambda v: v["cases"][0]["hours"][0].update(outdoor_c=6.),
                       lambda v: v.update(admitted=False)):
            value = deepcopy(self.value)
            mutate(value)
            value["admission_id"] = model.digest({k: v for k, v in value.items() if k != "admission_id"})
            with patch.object(model, "input_contract", return_value=self.contract), self.assertRaises(ValueError):
                model.register_input(model.canonical(value))

    def test_duplicate_and_nonfinite_JSON_refuse(self):
        for raw in (b'{"x":1,"x":2}', b'{"x":NaN}', b'{"x":1e999}'):
            with self.assertRaises(ValueError):
                model.strict_json(raw)

    def test_actual_source_contract_and_loaded_code_are_fixed(self):
        contract = model.input_contract()
        self.assertEqual(contract["schema"], "en03-joint-thermal-input-contract/1.0.0")
        with patch.object(model, "INPUT_CONTRACT_SHA256", "0" * 64), self.assertRaisesRegex(ValueError, "source-contract"):
            model.input_contract()


if __name__ == "__main__":
    unittest.main()
