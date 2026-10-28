"""T2: synthetic physics, chronology, optimization and execution faults."""

from dataclasses import replace
import itertools
import math
import unittest

from energy_orchestration.controllers import optimize, rule
from energy_orchestration.model import Frame, INITIAL, Observation, Scenario, generate, stamp
from energy_orchestration.physics import Action, candidates, metrics, transition, validate
from energy_orchestration.simulator import Simulator
from energy_orchestration.runner import replay, run


class DispatchTests(unittest.TestCase):
    def observation(self, frames, state=INITIAL):
        return Observation("tiny", 0, "2026-01-01T00:00:00Z", state, frames[0],
                           tuple(frames[1:]), len(frames), "2025-12-31T00:00:00Z")

    def test_losses_balance_and_bounds_across_all_transitions(self):
        for seed in range(6):
            for frame in generate(seed, 8).actual:
                for state in range(9):
                    for action in candidates(frame, state):
                        self.assertFalse(validate(frame, state, action))
                        self.assertGreaterEqual(metrics(frame, action)["conversion_loss_kwh"], 0)
                        self.assertLess(metrics(frame, action)["abs_balance_kwh"], 1e-9)

    def test_independent_validator_rejects_forged_actions(self):
        f = Frame(2, 1, 0.5, 0.2, 0.05, 4)
        good = transition(f, 4, 4)
        mutations = [replace(good, imported=math.nan), replace(good, charge=1, discharge=1),
                     replace(good, imported=5), replace(good, next_state=12),
                     replace(good, imported=0), replace(good, charge=-1),
                     replace(good, next_state=5), replace(good, served_critical=0.0),
                     replace(good, curtailed=8)]
        for bad in mutations:
            self.assertTrue(validate(f, 4, bad), bad)
        self.assertTrue(validate(f, 4, transition(f, 4, 3), final=True))

    def test_optimizer_matches_independent_exhaustive_enumeration(self):
        frames = [Frame(2, 0, 0, 0.1, 0.05, 4), Frame(2, 0, 0, 0.5, 0.05, 4),
                  Frame(1, 0, 0, 0.1, 0.05, 4)]
        exhaustive = []
        for path in itertools.product(range(9), repeat=3):
            if path[-1] < INITIAL:
                continue
            state, cost = INITIAL, 0
            try:
                for frame, nxt in zip(frames, path):
                    action = transition(frame, state, nxt)
                    cost += metrics(frame, action)["objective"]
                    state = nxt
            except ValueError:
                continue
            exhaustive.append((cost, path[0]))
        best = min(c for c, _ in exhaustive)
        winners = {n for c, n in exhaustive if abs(c - best) < 1e-9}
        self.assertIn(optimize(self.observation(frames)).next_state, winners)

    def test_terminal_inventory_and_oracle_lower_bound(self):
        scenario = generate(3, 12)
        costs = {}
        for policy in ("rule", "mpc", "oracle"):
            sim = Simulator(scenario)
            while sim.index < len(scenario.actual):
                obs = sim.observe()
                action = (rule(obs) if policy == "rule" else
                          optimize(obs, frames=scenario.actual[sim.index:]) if policy == "oracle" else
                          optimize(obs))
                sim.step(f"{policy}-{sim.index}", obs, action)
            costs[policy] = sim.score()["objective"]
            self.assertGreaterEqual(sim.state, INITIAL)
        self.assertLessEqual(costs["oracle"], min(costs["rule"], costs["mpc"]) + 1e-9)

    def test_causal_views_and_unavailable_forecasts(self):
        scenario = generate(2)
        sim = Simulator(scenario)
        obs = sim.observe()
        changed = replace(scenario, actual=(scenario.actual[0],) +
                          tuple(replace(f, load=f.load + 10) for f in scenario.actual[1:]))
        self.assertEqual(obs, Simulator(changed).observe())
        with self.assertRaises(ValueError):
            sim.observe(stamp(scenario.start, 1))
        with self.assertRaises(ValueError):
            replace(scenario, issued_at=stamp(scenario.start, 1))

    def test_duplicate_stale_and_cross_scenario_actions(self):
        sim = Simulator(generate(0, 8))
        obs = sim.observe()
        action = rule(obs)
        first = sim.step("op", obs, action)
        self.assertIs(sim.step("op", obs, action), first)
        self.assertEqual(sim.index, 1)
        with self.assertRaises(ValueError):
            sim.step("op", obs, replace(action, imported=999))
        with self.assertRaises(ValueError):
            sim.step("new", obs, action)
        foreign = replace(sim.observe(), scenario_id="foreign")
        with self.assertRaises(ValueError):
            sim.step("foreign", foreign, action)
        self.assertEqual(sim.index, 1)

    def test_faults_revalidate_fallback_and_retain_proposal(self):
        for fault in ("timeout", "missing_telemetry", "optimizer_failure", "invalid_json", "late_response"):
            sim = Simulator(generate(0, 8))
            obs = sim.observe()
            result = sim.step("fault", obs, None, reason=fault)
            self.assertTrue(result["fallback"])
            self.assertIn(fault, result["rejection_reasons"])
            self.assertIsNone(result["raw_proposal"])
            self.assertFalse(validate(obs.current, obs.state, Action(**result["executed_action"])))

    def test_outage_shedding_priority_and_external_infeasibility(self):
        frame = Frame(10, 0, 0, 0.2, 0.05, 0)
        action = transition(frame, 4, 2)
        self.assertFalse(validate(frame, 4, action))
        self.assertEqual(action.served_other, 0)
        self.assertGreater(metrics(frame, action)["unmet_critical_kwh"], 0)

    def test_no_feasible_terminal_fallback_stops_without_mutation(self):
        frame = Frame(10, 0, 0, 0.2, 0.05, 0)
        sim = Simulator(Scenario("stop", "2026-01-01T00:00:00Z", (frame,), (frame,),
                                 "2025-12-31T00:00:00Z", "outage"))
        sim.state = 0
        with self.assertRaisesRegex(ValueError, "controlled_stop"):
            sim.step("stop", sim.observe(), None)
        self.assertEqual(sim.index, 0)
        self.assertEqual(sim.state, 0)

    def test_negative_prices_and_horizon_boundary(self):
        frame = Frame(1, 0, 0, -0.2, -0.22, 4)
        action = optimize(self.observation([frame]))
        self.assertGreater(action.charge, 0)
        self.assertFalse(validate(frame, 4, action, final=True))
        with self.assertRaises(ValueError):
            optimize(self.observation([frame]), horizon=0)

    def test_nonfinite_proposal_is_archived_and_revalidated(self):
        sim = Simulator(generate(0, 8))
        obs = sim.observe()
        bad = replace(rule(obs), imported=math.nan)
        execution = sim.step("nonfinite", obs, bad)
        self.assertIn("nonfinite_action", execution["rejection_reasons"])
        self.assertEqual(execution["raw_proposal"]["imported"], "nan")
        self.assertTrue(execution["fallback"])

    def test_archive_replay_and_tampering(self):
        arm = {"arm_id": "fault", "policy": "mpc", "forecast": "vintage", "horizon": 4,
               "deadline_ms": 2000, "faults": {"2": "invalid_numeric", "4": "timeout"}}
        record = run(generate(0, 8), arm)
        self.assertEqual(replay(record), {"decisions": 8, "failed": False})
        record["decisions"][0]["executed_action"]["imported"] += 1
        with self.assertRaises(ValueError):
            replay(record)

    def test_robust_optimizer_matches_minimax_enumeration(self):
        frames = [Frame(2, 0.2, 0.3, 0.1, 0.05, 4), Frame(2, 0.2, 0.3, 0.5, 0.05, 4)]
        scores = []
        for first, last in itertools.product(range(9), repeat=2):
            if last < INITIAL:
                continue
            try:
                a = transition(frames[0], INITIAL, first)
                future_costs = []
                for sign in (-1, 0, 1):
                    stress = replace(frames[1], load=frames[1].load * (1 + sign * 0.2),
                                     pv=frames[1].pv * (1 - sign * 0.2),
                                     wind=frames[1].wind * (1 - sign * 0.2))
                    b = transition(stress, first, last)
                    future_costs.append(metrics(stress, b)["objective"])
            except ValueError:
                continue
            scores.append((metrics(frames[0], a)["objective"] + max(future_costs), first))
        best = min(c for c, _ in scores)
        choices = {s for c, s in scores if abs(c - best) < 1e-9}
        self.assertIn(optimize(self.observation(frames), robust=True).next_state, choices)


if __name__ == "__main__":
    unittest.main()

