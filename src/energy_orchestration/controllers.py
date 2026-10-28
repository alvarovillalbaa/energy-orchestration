"""Rule policy and exact finite-state nominal/rectangular-robust MPC."""

from dataclasses import replace
from functools import lru_cache
import math

from .model import INITIAL, STATES
from .physics import candidates, metrics, transition


def rule(observation):
    choices = candidates(observation.current, observation.state, final=observation.remaining == 1)
    if not choices:
        raise ValueError("no feasible terminal action")
    surplus = observation.current.pv + observation.current.wind - observation.current.load
    target = observation.state
    if surplus > 0.3:
        target += 1
    elif observation.current.buy > 0.25 or observation.current.grid == 0:
        target -= 1
    # Restore inventory early enough to meet the fixed episode terminal boundary.
    if observation.state < INITIAL and observation.remaining <= INITIAL - observation.state + 1:
        target += 1
    return min(choices, key=lambda a: (abs(a.next_state - target),
                                      metrics(observation.current, a)["objective"], a.next_state))


def forecast_frames(observation, mode, horizon):
    if mode not in ("vintage", "persistence"):
        raise ValueError("unknown causal forecast mode")
    future = observation.forecast[:max(0, horizon - 1)]
    if mode == "persistence":
        future = tuple(replace(f, load=observation.current.load, pv=observation.current.pv,
                               wind=observation.current.wind) for f in future)
    return (observation.current,) + tuple(future)


@lru_cache(maxsize=8192)
def stage_cost(frame, state, next_state, robust):
    action = transition(frame, state, next_state)
    costs = [metrics(frame, action)["objective"]]
    if robust:
        for sign in (-1, 1):
            stress = replace(frame, load=frame.load * (1 + sign * 0.2),
                             pv=max(0.0, frame.pv * (1 - sign * 0.2)),
                             wind=max(0.0, frame.wind * (1 - sign * 0.2)))
            try:
                recourse = transition(stress, state, next_state)
            except ValueError:
                return math.inf
            costs.append(metrics(stress, recourse)["objective"])
    return max(costs)


def best_transition(frame, state, tail, robust):
    best = (math.inf, None)
    for action in candidates(frame, state):
        cost = stage_cost(frame, state, action.next_state, robust) + tail[action.next_state]
        if cost < best[0] - 1e-12:
            best = cost, action
    return best


@lru_cache(maxsize=256)
def value_function(frames, robust):
    # Terminal inventory is enforced even when the planning horizon is shorter
    # than the episode. Cache immutable forecast suffixes within bounded memory.
    if not frames:
        return tuple(0.0 if state >= INITIAL else math.inf for state in range(STATES))
    tail = value_function(frames[1:], robust)
    return tuple(best_transition(frames[0], state, tail, robust)[0] for state in range(STATES))


def optimize(observation, *, mode="vintage", horizon=96, robust=False, frames=None):
    if horizon < 1:
        raise ValueError("horizon must be positive")
    frames = tuple(frames) if frames is not None else forecast_frames(observation, mode, horizon)
    # Only future uncertainty is adversarial; current telemetry is shared by all arms.
    tail = value_function(frames[1:], robust)
    _, action = best_transition(frames[0], observation.state, tail, False)
    if action is None:
        raise ValueError("optimization infeasible")
    return action

