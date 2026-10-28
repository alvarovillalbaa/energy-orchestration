"""Local decision loop, complete failed-run ledger and deterministic replay."""

from dataclasses import asdict
import time

from .controllers import optimize, rule
from .model import scenario_dict, scenario_from_dict
from .physics import Action
from .simulator import Simulator, digest


def run(scenario, arm):
    sim = Simulator(scenario)
    timings = []
    faults = []
    failure = None
    started = time.perf_counter()
    while sim.index < len(scenario.actual):
        obs = sim.observe()
        before = time.perf_counter()
        reason = None
        try:
            if arm["policy"] == "rule":
                action = rule(obs)
            elif arm["policy"] == "oracle":
                action = optimize(obs, frames=scenario.actual[sim.index:])
            elif arm["policy"] in ("mpc", "robust"):
                action = optimize(obs, mode=arm["forecast"], horizon=arm["horizon"],
                                  robust=arm["policy"] == "robust")
            else:
                raise ValueError("unknown policy")
        except ValueError as exc:
            action, reason = None, "optimizer_failure: " + str(exc)
        elapsed_ms = (time.perf_counter() - before) * 1000
        if elapsed_ms > arm["deadline_ms"]:
            action, reason = None, "late_local_response"
        fault = arm.get("faults", {}).get(str(sim.index))
        if fault:
            if fault == "invalid_numeric":
                action = Action(4, 0, 0, 999, 0, 0, 0, 0)
            else:
                action, reason = None, fault
            faults.append({"index": sim.index, "type": fault})
        try:
            sim.step(f"{scenario.scenario_id}-{sim.index}", obs, action, reason=reason)
        except ValueError as exc:
            failure = {"index": sim.index, "reason": str(exc),
                       "proposal": asdict(action) if action else None,
                       "controller_reason": reason}
            break
        timings.append({"policy_ms": elapsed_ms,
                        "decision_ms": (time.perf_counter() - before) * 1000})
    return {"scenario": scenario_dict(scenario), "scenario_sha256": digest(scenario_dict(scenario)),
            "arm": arm, "configuration_sha256": digest(arm), "decisions": sim.ledger,
            "failure": failure, "faults": faults,
            "score": sim.score() if failure is None else None,
            "timings": timings, "elapsed_ms": (time.perf_counter() - started) * 1000,
            "usage": {"model_calls": 0, "tool_calls": 0, "input_tokens": 0,
                      "output_tokens": 0, "provider_spend_eur": 0,
                      "controller_attempts": len(timings) + bool(failure)}}


def replay(record):
    if digest(record["scenario"]) != record["scenario_sha256"]:
        raise ValueError("scenario digest mismatch")
    if digest(record["arm"]) != record["configuration_sha256"]:
        raise ValueError("configuration digest mismatch")
    sim = Simulator(scenario_from_dict(record["scenario"]))
    for old in record["decisions"]:
        obs = sim.observe()
        proposal = old["raw_proposal"]
        if isinstance(proposal, dict):
            proposal = Action(**proposal)
        reasons = old["rejection_reasons"]
        # Model/schema reasons are recomputed. Injected controller failures are
        # archived observable inputs, not a fresh provider execution.
        controller_reasons = [r for r in reasons if r not in {
            "malformed_action", "nonfinite_action", "state_limit", "negative_power",
            "power_limit", "mutual_exclusivity", "grid_limit", "curtailment_limit",
            "service_priority", "battery_balance", "site_balance", "terminal_inventory",
            "charging_while_shedding"}]
        reason = controller_reasons[0] if controller_reasons else None
        fresh = sim.step(old["operation_id"], obs, proposal, reason=reason)
        if fresh != old:
            raise ValueError("replay divergence at " + old["operation_id"])
    if record["failure"] is None:
        if sim.score() != record["score"]:
            raise ValueError("replay score mismatch")
    else:
        failure = record["failure"]
        if sim.index != failure["index"]:
            raise ValueError("failed-run index mismatch")
        proposal = Action(**failure["proposal"]) if failure["proposal"] else None
        try:
            sim.step(f"{sim.scenario.scenario_id}-{sim.index}", sim.observe(), proposal,
                     reason=failure["controller_reason"])
        except ValueError as exc:
            if str(exc) != failure["reason"]:
                raise ValueError("failed-run reason mismatch") from exc
        else:
            raise ValueError("archived failure did not recur")
    return {"decisions": sim.index, "failed": record["failure"] is not None}

