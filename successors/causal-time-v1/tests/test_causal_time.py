"""Synthetic causal-clock counterexamples and unchanged physical dispatch checks."""

from copy import deepcopy
from dataclasses import asdict, replace
from datetime import timedelta
import json
import math
from pathlib import Path
import unittest

from causal_energy_v1 import (Simulator, canonical, instant, replay, run,
                              scenario_from_dict, source_binding)
from energy_orchestration.controllers import optimize, rule
from energy_orchestration.model import Frame, Observation, Scenario, generate, scenario_dict
from energy_orchestration.runner import run as old_run
from energy_orchestration.simulator import Simulator as OldSimulator


def fixture():
    return json.loads(json.dumps(scenario_dict(generate(0, 4))))


def arm(policy="mpc"):
    return {"arm_id": "clock-test-" + policy, "policy": policy, "forecast": "vintage",
            "horizon": 4, "deadline_ms": 2000}


class CausalTimeTests(unittest.TestCase):
    def test_baseline_counterexample_and_future_instant_rejection(self):
        data = fixture()
        data.update(start="2026-01-01T00:00:00Z", issued_at="2025-12-31T23:00:00-02:00")
        f = Frame(**data["actual"][0])
        future = replace(f, load=9.)
        old = Scenario("red", data["start"], (f, f), (f, future), data["issued_at"], "synthetic")
        self.assertEqual(OldSimulator(old).observe().forecast, (future,))
        self.assertEqual(instant(old.issued_at) - instant(OldSimulator(old).observe().observed_at), timedelta(hours=1))
        with self.assertRaisesRegex(ValueError, "after scenario start"):
            scenario_from_dict(data)
        with self.assertRaises(ValueError):
            Simulator(old)
        with self.assertRaises(ValueError):
            run(data, arm())

    def test_fractional_second_order_corrected(self):
        data = fixture()
        data.update(start="2026-01-01T00:00:00.500000Z", issued_at="2026-01-01T00:00:00Z")
        with self.assertRaises(ValueError):
            Scenario(data["scenario_id"], data["start"], (Frame(**data["actual"][0]),),
                     (Frame(**data["forecast"][0]),), data["issued_at"], data["regime"])
        accepted = scenario_from_dict(data)
        self.assertEqual(instant(accepted.start) - instant(accepted.issued_at), timedelta(seconds=.5))
        data["issued_at"] = "2026-01-01T00:00:00.500001Z"
        with self.assertRaises(ValueError):
            scenario_from_dict(data)

    def test_equivalent_offset_instants_normalize_identically(self):
        data = fixture()
        data.update(start="2026-01-01T01:00:00+01:00", issued_at="2025-12-31T19:00:00-05:00")
        accepted = scenario_from_dict(data)
        self.assertEqual(accepted.start, accepted.issued_at)
        self.assertEqual(accepted.start, "2026-01-01T00:00:00.000000Z")
        utc = dict(data, start="2026-01-01T00:00:00Z", issued_at="2026-01-01T00:00:00.000000+00:00")
        self.assertEqual(accepted, scenario_from_dict(utc))

    def test_naive_bad_calendar_and_unsupported_precision_rejected(self):
        for stamp in ("2026-01-01T00:00:00", "2026-02-30T00:00:00Z", "2026-01-01T00:00:00.0000001Z",
                      "2026-01-01T00:00:00+25:00", "2026-01-01", None):
            with self.subTest(stamp=stamp), self.assertRaises(ValueError):
                instant(stamp)

    def test_offset_component_ranges_are_checked_before_python_normalization(self):
        self.assertEqual(canonical("2026-01-01T00:00:00+00:59"), "2025-12-31T23:01:00.000000Z")
        self.assertEqual(canonical("2026-01-01T00:00:00-00:59"), "2026-01-01T00:59:00.000000Z")
        self.assertEqual(canonical("2026-01-01T00:00:00+23:59"), "2025-12-31T00:01:00.000000Z")
        self.assertEqual(canonical("2026-01-01T00:00:00-00:00"), "2026-01-01T00:00:00.000000Z")
        for offset in ("+00:60", "+01:99", "-00:60", "-01:99", "+24:00", "-24:00"):
            with self.subTest(offset=offset), self.assertRaisesRegex(ValueError, "offset hour/minute"):
                instant("2026-01-01T00:00:00" + offset)

    def test_rows_finite_sample_domains_and_fixed_horizon(self):
        for value in (math.nan, math.inf, True, "1", 10**1000):
            data = fixture()
            data["forecast"][0]["load"] = value
            with self.subTest(value=str(value)[:30]), self.assertRaises(ValueError):
                scenario_from_dict(data)
        data = fixture()
        data["forecast"].pop()
        with self.assertRaises(ValueError):
            scenario_from_dict(data)
        data = fixture()
        data["interval_hours"] = .5
        with self.assertRaises(ValueError):
            scenario_from_dict(data)

    def test_cross_midnight_and_equivalent_as_of_instants(self):
        data = fixture()
        data.update(start="2026-01-01T23:45:00Z", issued_at="2026-01-01T23:45:00Z")
        sim = Simulator(data)
        self.assertEqual(sim.observe("2026-01-02T00:45:00+01:00"), sim.observe())
        obs = sim.observe()
        equivalent = replace(obs, observed_at="2026-01-02T00:45:00+01:00", issued_at="2026-01-01T18:45:00-05:00")
        first = sim.step("first", equivalent, rule(obs))
        self.assertEqual(sim.observe().observed_at, "2026-01-02T00:00:00Z")
        self.assertIs(sim.step("first", equivalent, rule(obs)), first)

    def test_bad_reset_and_row_timing_refused_before_mutation(self):
        sim = Simulator(fixture())
        obs = sim.observe()
        sim.step("one", obs, rule(obs))
        before = deepcopy((sim.scenario, sim.index, sim.state, sim.ledger, sim.operations))
        bad = fixture()
        bad["issued_at"] = "2027-01-01T00:00:00Z"
        with self.assertRaises(ValueError):
            sim.reset(bad)
        current = sim.observe()
        for change in ({"observed_at": "2026-01-01T00:30:00Z"},
                       {"issued_at": "2027-01-01T00:00:00Z"}, {"remaining": 99}, {"state": True}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                sim.step("bad", replace(current, **change), rule(current))
        self.assertEqual((sim.scenario, sim.index, sim.state, sim.ledger, sim.operations), before)

    def test_future_actual_rows_cannot_change_current_causal_action(self):
        data = fixture()
        changed = deepcopy(data)
        for row in changed["actual"][1:]:
            row["load"] += 100
        a, b = Simulator(data).observe(), Simulator(changed).observe()
        self.assertEqual(a, b)
        self.assertEqual(optimize(a), optimize(b))

    def test_run_replay_source_and_normalization_tamper(self):
        data = fixture()
        data.update(start="2026-01-01T01:00:00+01:00", issued_at="2025-12-31T19:00:00-05:00")
        artifact = run(data, arm())
        self.assertEqual(replay(artifact)["decisions"], 4)
        for mutate in (lambda r: r["record"]["scenario"].update(issued_at="2027-01-01T00:00:00Z"),
                       lambda r: r["source_binding"].update(freeze_sha256="0" * 64),
                       lambda r: r["submitted_scenario"].update(issued_at="2027-01-01T00:00:00Z"),
                       lambda r: r.update(information_regime="perfect_future_research_bound")):
            bad = deepcopy(artifact)
            mutate(bad)
            with self.assertRaises(ValueError):
                replay(bad)

    def test_original_supported_dispatch_unchanged_and_oracle_label_retained(self):
        original = generate(2, 4)
        old = old_run(original, arm())
        fresh = run(original, arm())["record"]
        self.assertEqual(old["score"], fresh["score"])
        self.assertEqual([row["executed_action"] for row in old["decisions"]],
                         [row["executed_action"] for row in fresh["decisions"]])
        bound = run(original, arm("oracle"))
        self.assertEqual(bound["information_regime"], "perfect_future_research_bound")
        self.assertEqual(replay(bound)["information_regime"], "perfect_future_research_bound")
        self.assertEqual(len(source_binding()["files"]), 16)


if __name__ == "__main__":
    unittest.main()
