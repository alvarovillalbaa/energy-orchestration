"""Manufactured algorithm checks, never registered study outcomes."""

from copy import deepcopy
from datetime import datetime, timedelta, timezone
from fractions import Fraction as F
from itertools import product
import math
import unittest
from unittest.mock import patch

import optimizer as model
from energy_orchestration.model import Frame


def flat_frames(load=1., pv=0., grid=2.):
    return tuple(Frame(load, pv, 0., .2, .05, grid) for _ in range(4))


def thermal_hour(required, cop):
    """Authored two-hour oracle edges from independent rational balances."""
    edges = []
    for source, target in product(range(7), repeat=2):
        delta = F(target) - F(99, 100) * source
        charge = max(F(0), delta) / F(19, 20)
        discharge = max(F(0), -delta) * F(19, 20)
        produced = F(required) + charge - discharge
        valid = min(produced, charge, discharge) >= 0 and max(charge, discharge) <= 6 and produced <= 22
        hp = min(max(F(0), produced), F(16))
        backup = max(F(0), produced - 16)
        auxiliary = F(1, 50) + (F(1, 5) if produced > 0 else F(0))
        power = hp / F(cop) + backup + auxiliary
        edges.append({"edge_id": f"{required}/{cop}/{source}/{target}", "source_state": source,
                      "target_state": target, "valid": bool(valid), "electrical_kw": float(power),
                      "action": {"heat_kw": float(hp), "backup_kw": float(backup), "cool_kw": 0.,
                                 "charge_kw": float(charge), "discharge_kw": float(discharge), "supply_c": 35.,
                                 "flow_kg_s": float((hp + backup) / (F("4.18") * 5))}})
    return {"required_useful_heat_kw": float(required), "cop": float(cop), "edges": edges}


def manufactured_execution_case(hours):
    start = datetime(2026, 1, 1, tzinfo=timezone.utc)
    stamp = lambda value: value.isoformat().replace("+00:00", "Z")
    hours = deepcopy(hours)
    for index, hour in enumerate(hours):
        hour.update(hour_index=index, start_utc=stamp(start + timedelta(hours=index)),
                    end_utc=stamp(start + timedelta(hours=index + 1)), outdoor_c=(10. if index == 0 else -10.),
                    internal_kw=1., price_eur_kwh=.2)
        for edge in hour["edges"]:
            edge["action"].update(observation_id=hour["start_utc"], end_utc=hour["end_utc"])
    return {"scenario_id": "manufactured-two-hour", "physical_asset_id": "unobserved-toy",
            "plant": {"rated_kw": 16., "backup_kw": 6., "storage_power_kw": 6., "flow_max_kg_s": 2.,
                      "loss_per_h": .01, "charge_efficiency": .95, "discharge_efficiency": .95,
                      "control_kw": .02, "pump_kw": .12, "fan_kw": .08,
                      "heating": {"source_c": [-10., 10.], "supply_c": [30., 40.], "cop": [[2.4, 2.4], [3.4, 3.4]]}},
            "scenario": {"supply_c": 35., "return_c": 30., "capacitance_kwh_k": 5., "conductance_kw_k": .2},
            "hours": hours}


class KernelTests(unittest.TestCase):
    def test_best_and_lexical_routes_match_exhaustive_four_step_search(self):
        frames = flat_frames(grid=4.)
        kernel = model.battery_kernel(frames)
        feasible = []
        for middle in product(range(9), repeat=3):
            states = (4,) + middle + (4,)
            try:
                actions = [model.full_service_action(frame, a, b)
                           for frame, a, b in zip(frames, states, states[1:])]
            except ValueError:
                continue
            cost = sum((F.from_float(action.imported) / 4 for action in actions), F(0))
            feasible.append((cost, states))
        self.assertTrue(feasible)
        self.assertEqual((kernel.best[4, 4].cost, kernel.best[4, 4].states), min(feasible))
        lexical = min(feasible, key=lambda item: item[1])
        self.assertEqual((kernel.feasible[4, 4].cost, kernel.feasible[4, 4].states), lexical)
        self.assertGreater(kernel.feasible[4, 4].cost, kernel.best[4, 4].cost)
        self.assertEqual(kernel.best[4, 4].states, (4, 4, 4, 4, 4))

    def test_lattice_infeasibility_is_not_continuous_infeasibility(self):
        frames = tuple(Frame(load, pv, 0., .2, .05, 0.) for load, pv in
                       ((0., .5), (.3, 0.), (0., 0.), (0., 0.)))
        self.assertNotIn((4, 4), model.battery_kernel(frames).best)
        # A separate continuous witness obeys the same underlying balances.
        charge, discharge, dt, efficiency = F(10, 27), F(3, 10), F(1, 4), F(9, 10)
        self.assertEqual(dt * efficiency * charge, F(1, 12))
        self.assertEqual(dt * discharge / efficiency, F(1, 12))
        self.assertLessEqual(charge, F(1, 2))
        self.assertLessEqual(discharge, 3)
        bounds = model.window_bounds([{"required_useful_heat_kw": 0., "cop": 3.}], [frames])
        self.assertFalse(bounds[0]["violated_beyond_arithmetic_support"])

    def test_full_delivery_is_a_hard_gate(self):
        frames = flat_frames(load=1., grid=0.)
        self.assertNotIn((4, 4), model.battery_kernel(frames).best)
        with self.assertRaisesRegex(ValueError, "unserved"):
            model.full_service_action(frames[0], 4, 4)


class JointTests(unittest.TestCase):
    def setUp(self):
        self.hours = [thermal_hour(1, F(17, 5)), thermal_hour(5, F(12, 5))]
        self.frames = [flat_frames(), flat_frames(pv=2.)]
        self.problem = model.prepare_problem(self.hours, self.frames)

    def test_two_hour_independent_rational_oracle(self):
        result = model.compare_algorithms(self.problem)
        self.assertTrue(result["feasible"])
        self.assertEqual(result["seed"]["thermal_states"], (0, 0, 0))
        self.assertEqual(result["seed"]["battery_states"], (4,) * 9)
        self.assertEqual(result["coordinate"]["thermal_states"], (0, 1, 0))
        self.assertEqual(result["coordinate"]["battery_states"], (4,) * 9)
        self.assertEqual(result["joint"]["thermal_states"], (0, 4, 0))
        self.assertEqual(result["joint"]["battery_states"], (4, 3, 2, 1, 0, 1, 2, 3, 4))
        self.assertTrue(math.isclose(float(result["coordinate"]["cost"]), float(F(4240613, 1550400)), abs_tol=1e-12))
        self.assertTrue(math.isclose(float(result["joint"]["cost"]), float(F(3138923, 1162800)), abs_tol=1e-12))
        self.assertTrue(math.isclose(float(result["coordinate"]["cost"] - result["joint"]["cost"]),
                                     float(F(166147, 4651200)), abs_tol=1e-12))

    def test_coordinate_holds_every_quarter_state_and_is_monotone(self):
        seed = model.feasible_seed(self.problem)
        thermal = model.optimize_thermal_given_battery(self.problem, seed["battery_states"])
        self.assertEqual(thermal["battery_states"], seed["battery_states"])
        coordinate = model.optimize_battery_given_thermal(self.problem, thermal["thermal_states"])
        self.assertEqual(coordinate["thermal_states"], thermal["thermal_states"])
        self.assertLessEqual(coordinate["cost"], thermal["cost"])
        self.assertLessEqual(thermal["cost"], seed["cost"])
        self.assertEqual(coordinate["battery_states"][0], coordinate["battery_states"][-1])
        self.assertEqual(coordinate["thermal_states"][0], coordinate["thermal_states"][-1])

    def test_infeasible_case_retained_for_both_arms(self):
        problem = model.prepare_problem(self.hours, [flat_frames(grid=0.), flat_frames(grid=0.)])
        result = model.compare_algorithms(problem)
        self.assertFalse(result["feasible"])
        self.assertIsNone(result["seed"])
        self.assertIsNone(result["coordinate"])
        self.assertIsNone(result["joint"])

    def test_refused_thermal_edges_are_not_optimized(self):
        edge = next(e for e in self.hours[0]["edges"] if e["source_state"] == 0 and e["target_state"] == 6)
        self.assertFalse(edge["valid"])
        self.assertNotIn(edge["edge_id"], self.problem.kernels[0])
        duplicate = deepcopy(self.hours)
        duplicate[0]["edges"].append(deepcopy(duplicate[0]["edges"][0]))
        duplicate[0]["edges"][-1]["edge_id"] += "-duplicate-pair"
        with self.assertRaisesRegex(ValueError, "state pair"):
            model.prepare_problem(duplicate, self.frames)

    def test_selected_paths_replay_raw_thermal_states_and_native_bus(self):
        case = manufactured_execution_case(self.hours)
        problem = model.prepare_problem(case["hours"], self.frames)
        selected = model.compare_algorithms(problem)
        for key in ("coordinate", "joint"):
            result = model.execute_path(case, problem, selected[key], key, 2.)
            self.assertEqual(result["status"], "completed")
            self.assertTrue(result["integrated_service_valid"])
            self.assertEqual(result["executed_slots"], 8)
            self.assertEqual(result["score"]["terminal_state_kwh"], 1.)
            trace = result["thermal_replay"]["trace"]
            self.assertEqual(trace[0]["raw_store_after_kwh"], trace[1]["raw_store_before_kwh"])
            self.assertEqual(trace[0]["temperature_after_c"], trace[1]["temperature_before_c"])
            self.assertAlmostEqual(result["thermal_replay"]["terminal_store_error_kwh"], 0.)

    def test_bad_thermal_command_retains_failed_prefix_without_site_score(self):
        case = manufactured_execution_case(self.hours)
        problem = model.prepare_problem(case["hours"], self.frames)
        selected = model.optimize_joint(problem)
        edge = next(e for e in case["hours"][1]["edges"] if e["edge_id"] == selected["edge_ids"][1])
        edge["action"]["observation_id"] = "stale"
        result = model.execute_path(case, problem, selected, "joint", 2.)
        self.assertFalse(result["integrated_service_valid"])
        self.assertEqual(result["thermal_replay"]["computed_hours"], 1)
        self.assertEqual(result["thermal_replay"]["uncomputed_hours"], 1)
        self.assertEqual(result["executed_slots"], 0)
        self.assertIsNone(result["score"])

    def test_post_execution_scoring_failure_retains_all_executed_actions(self):
        case = manufactured_execution_case(self.hours)
        problem = model.prepare_problem(case["hours"], self.frames)
        selected = model.optimize_joint(problem)
        with patch.object(model.Simulator, "score", side_effect=RuntimeError("authored post-execution score failure")):
            result = model.execute_path(case, problem, selected, "joint", 2.)
        self.assertEqual(result["status"], "post_execution_validation_failed")
        self.assertEqual(result["executed_slots"], 8)
        self.assertEqual(len(result["ledger"]), 8)
        self.assertFalse(result["integrated_service_valid"])
        self.assertIsNone(result["score"])
        self.assertEqual(result["failure"]["reason"], "authored post-execution score failure")

    def test_unexpected_native_fallback_retains_the_actual_execution(self):
        case = manufactured_execution_case(self.hours)
        problem = model.prepare_problem(case["hours"], self.frames)
        selected = model.optimize_joint(problem)
        original = model.Simulator.step
        def marked_fallback(simulator, *args, **kwargs):
            execution = original(simulator, *args, **kwargs)
            execution["fallback"] = True
            execution["rejection_reasons"] = ["authored unexpected fallback"]
            return execution
        with patch.object(model.Simulator, "step", marked_fallback):
            result = model.execute_path(case, problem, selected, "joint", 2.)
        self.assertEqual(result["status"], "execution_failed")
        self.assertEqual(result["executed_slots"], 1)
        self.assertTrue(result["ledger"][0]["fallback"])
        self.assertEqual(result["ledger"][0]["rejection_reasons"], ["authored unexpected fallback"])
        self.assertIn("raw_proposal", result["ledger"][0])
        self.assertIsNone(result["score"])


class BoundTests(unittest.TestCase):
    def test_interior_bound_violation_and_boundary_inventory_credits(self):
        hours = [{"required_useful_heat_kw": q, "cop": 2.} for q in (0., 10., 0.)]
        frames = [flat_frames(load=2., grid=2.)] * 3
        bounds = model.window_bounds(hours, frames)
        interior = next(b for b in bounds if (b["start_hour"], b["end_hour"]) == (1, 2))
        self.assertAlmostEqual(interior["electrical_lower_kwh"], 4.15)
        self.assertAlmostEqual(interior["electrical_upper_kwh"], 3.8)
        self.assertAlmostEqual(interior["margin_kwh_e"], .35)
        self.assertTrue(interior["violated_beyond_arithmetic_support"])
        whole = next(b for b in bounds if (b["start_hour"], b["end_hour"]) == (0, 3))
        self.assertEqual(whole["battery_credit_kwh_e"], 0)
        self.assertEqual(whole["thermal_credit_kwh_th"], 0)
        prefix = next(b for b in bounds if (b["start_hour"], b["end_hour"]) == (0, 1))
        suffix = next(b for b in bounds if (b["start_hour"], b["end_hour"]) == (2, 3))
        self.assertEqual(prefix["battery_credit_kwh_e"], .9)
        self.assertEqual(prefix["thermal_credit_kwh_th"], 0)
        self.assertEqual(suffix["battery_credit_kwh_e"], .9)


if __name__ == "__main__":
    unittest.main()
