"""Execution gate with observation identity, stale rejection and idempotency."""

from dataclasses import asdict
import hashlib
import json
import math

from .model import INITIAL, Observation, stamp
from .physics import candidates, metrics, validate


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                                    allow_nan=False).encode()).hexdigest()


def archive_value(value):
    if isinstance(value, float) and not math.isfinite(value):
        return str(value)
    if isinstance(value, dict):
        return {k: archive_value(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [archive_value(v) for v in value]
    return value


class Simulator:
    def __init__(self, scenario):
        self.reset(scenario)

    def reset(self, scenario):
        self.scenario = scenario
        self.index = 0
        self.state = INITIAL
        self.ledger = []
        self.operations = {}
        return self.observe()

    def observe(self, as_of=None):
        if self.index >= len(self.scenario.actual):
            raise ValueError("episode complete")
        timestamp = stamp(self.scenario.start, self.index)
        if as_of is not None and as_of != timestamp:
            raise ValueError("observation time must equal current simulator time")
        if self.scenario.issued_at > timestamp:
            raise ValueError("future forecast issuance")
        return Observation(self.scenario.scenario_id, self.index, timestamp, self.state,
                           self.scenario.actual[self.index], self.scenario.forecast[self.index + 1:],
                           len(self.scenario.actual) - self.index, self.scenario.issued_at)

    def step(self, operation_id, observation, proposal, *, reason=None):
        proposal_data = asdict(proposal) if hasattr(proposal, "__dataclass_fields__") else proposal
        proposal_data = archive_value(proposal_data)
        fingerprint = digest({"observation": asdict(observation), "proposal": proposal_data,
                              "reason": reason})
        if operation_id in self.operations:
            old_fingerprint, execution = self.operations[operation_id]
            if fingerprint != old_fingerprint:
                raise ValueError("idempotency conflict")
            return execution
        if observation != self.observe():
            raise ValueError("stale or foreign observation")
        frame = observation.current
        errors = validate(frame, self.state, proposal, final=observation.remaining == 1)
        if reason:
            errors.append(reason)
        action = proposal
        fallback = bool(errors)
        if fallback:
            feasible = candidates(frame, self.state, final=observation.remaining == 1)
            if not feasible:
                raise ValueError("controlled_stop: no feasible fallback; no state update")
            action = min(feasible, key=lambda a: (metrics(frame, a)["objective"], a.next_state))
        if validate(frame, self.state, action, final=observation.remaining == 1):
            raise AssertionError("fallback failed independent validation")
        observation_data = asdict(observation)
        observation_data["forecast"] = {"sha256": digest(observation_data["forecast"]),
                                        "count": len(observation.forecast)}
        execution = {"operation_id": operation_id, "observation": observation_data,
                     "raw_proposal": proposal_data, "executed_action": asdict(action),
                     "rejection_reasons": errors, "fallback": fallback,
                     "state_before": self.state, "state_after": action.next_state,
                     "metrics": metrics(frame, action)}
        self.state = action.next_state
        self.index += 1
        self.ledger.append(execution)
        self.operations[operation_id] = fingerprint, execution
        return execution

    def score(self):
        if self.index != len(self.scenario.actual):
            raise ValueError("incomplete episode; retain as failure, not a score")
        totals = {key: sum(e["metrics"][key] for e in self.ledger)
                  for key in self.ledger[0]["metrics"]}
        totals.update({"decisions": len(self.ledger),
                       "fallbacks": sum(e["fallback"] for e in self.ledger),
                       "terminal_state_kwh": self.state * 0.25,
                       "external_infeasibility_intervals": sum(
                           e["metrics"]["unmet_critical_kwh"] + e["metrics"]["unmet_other_kwh"] > 1e-9
                           for e in self.ledger)})
        return totals

