"""Finite joint thermal/battery dispatch with a matched coordinate baseline.

Costs are exact Fractions of the native binary64 import powers. Exactness is
on that declared finite weighted graph, not a continuous or measured plant.
The common seed uses a separate lexicographically feasible quarter-hour route;
it never borrows an energy-optimal route from the optimization kernel.
"""

from dataclasses import asdict, dataclass, replace
from datetime import datetime, timedelta, timezone
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
import re

import energy_orchestration.model as native_model
from energy_orchestration.model import DT, EFF, INITIAL, POWER, STATES, STEP, Frame, Scenario
from energy_orchestration.physics import transition, validate
from energy_orchestration.simulator import Simulator

VERSION = "en03-joint-thermal-dispatch/1.0.0"
HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
IMPLEMENTATION_SHA256 = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
NATIVE_PINS = {
    "src/energy_orchestration/__init__.py": "e87084260481543ebca7732b7dd73ff43a15138838677c6e843897aa6f025385",
    "src/energy_orchestration/model.py": "4e7edadea0cbaefff18b01c7a97e8bce7cdba6ede8f45aaf620222ca2a060eac",
    "src/energy_orchestration/physics.py": "749a7a87df9afcbb527e3acfe78c2004c0dd4169e60c91d609a9ac5bccd1b0be",
    "src/energy_orchestration/simulator.py": "a95ecf229d65941da1baf3e1b03813367a809977a034f470f4dd04ae4151e0a0",
}
SERVICE_TOLERANCE_KW = 1e-9
ENERGY_TOLERANCE_KWH = 1e-8
THERMAL_STATES = 7
INPUT_CONTRACT_SHA256 = "2d83744cb548557defbb26908a1e5d3f126db6e99364c088f4364a42fd16466e"
MAX_INPUT_BYTES = 16_000_000


def require(condition, message):
    if not condition:
        raise ValueError(message)


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def strict_json(raw):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            require(key not in result, "duplicate JSON field")
            result[key] = value
        return result
    value = json.loads(raw, object_pairs_hook=unique)
    canonical(value)
    return value


def instant(value):
    require(isinstance(value, str) and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z", value),
            "canonical UTC-second clock required")
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def input_contract():
    source_binding()
    raw = (HERE / "input-contract.json").read_bytes()
    require(hashlib.sha256(raw).hexdigest() == INPUT_CONTRACT_SHA256, "input source-contract changed")
    return strict_json(raw)


def validate_admission(value, contract):
    """Strict finite handoff gate; EN05 owns full local-physics reconstruction."""
    producer = contract["producer_contract"]
    require(value["schema"] == contract["admission_schema"] and value["admitted"] is True and
            value["admission_status"] == "admitted" and value["issues"] == [], "thermal graph was not admitted")
    require(value["admission_id"] == digest({k: v for k, v in value.items() if k != "admission_id"}),
            "admission identity changed")
    require(value["implementation_sha256"] == contract["admission_implementation_sha256"] and
            value["source_contract_sha256"] == contract["admission_source_contract_sha256"] and
            value["producer_source_binding"] == producer["source_binding"] and
            value["producer_protocol_sha256"] == producer["producer_protocol_sha256"] and
            value["producer_schema"] == producer["producer_schema"], "unregistered admission or producer source")
    require(value["units"] == contract["units"] and value["evidence_class"] == "simulated" and
            value["empirical_validation"] is False and value["control_authority"] == "none",
            "unsupported units, evidence or authority")
    require(value["complete_delivery_requirements"] == producer["path_requirements"], "whole-path service boundary changed")
    counts = value["counts"]
    for key, expected in (("scheduled_cases", 3), ("scheduled_hours", 144), ("scheduled_edges", 7056),
                          ("verified_hours", 144), ("verified_edges", 7056)):
        require(type(counts[key]) is int and counts[key] == expected, "complete admitted denominator required")
    require([case["scenario_id"] for case in value["cases"]] == producer["case_order"], "registered scenario order changed")
    valid = 0
    for case in value["cases"]:
        bound = producer["cases"][case["scenario_id"]]
        require(digest(case["plant"]) == case["plant_configuration_sha256"] == bound["plant_configuration_sha256"] and
                digest(case["scenario"]) == bound["scenario_sha256"] and
                digest(case["scenario"]["intervals"]) == case["forcing_sha256"] == bound["forcing_sha256"],
                "registered plant, scenario or forcing changed")
        require(all(case[key] == producer[key] for key in ("physical_asset_id", "control_owner", "control_variable")),
                "physical asset/control ownership changed")
        require(len(case["hours"]) == 48 and len(case["scenario"]["intervals"]) == 48, "complete 48-hour case required")
        start = instant(producer["start_utc"])
        for index, hour in enumerate(case["hours"]):
            forcing = case["scenario"]["intervals"][index]
            require(type(hour["hour_index"]) is int and hour["hour_index"] == index and
                    instant(hour["start_utc"]) == start + timedelta(hours=index) and
                    instant(hour["end_utc"]) == start + timedelta(hours=index + 1) and
                    instant(hour["forecast_issued_utc"]) == start, "hour chronology or information availability changed")
            require(all(hour[key] == forcing[key] for key in
                        ("start_utc", "end_utc", "forecast_issued_utc", "outdoor_c", "internal_kw", "price_eur_kwh")),
                    "hour metadata differs from pinned scenario")
            require(len(hour["edges"]) == 49, "complete thermal state-pair matrix required")
            for offset, edge in enumerate(hour["edges"]):
                before, after = divmod(offset, 7)
                require(type(edge["source_state"]) is int and type(edge["target_state"]) is int and
                        (edge["source_state"], edge["target_state"]) == (before, after), "missing, duplicate or reordered thermal state pair")
                require(type(edge["valid"]) is bool and edge["edge_id"] == digest({k: v for k, v in edge.items() if k != "edge_id"}),
                        "thermal edge eligibility/identity changed")
                valid += edge["valid"]
    require(type(counts["valid_edges"]) is int and type(counts["refused_edges"]) is int and
            counts["valid_edges"] == valid and counts["refused_edges"] == 7056 - valid, "edge disposition totals changed")


def register_input(raw):
    """Exclusive registration is performed by the study CLI before selection."""
    require(isinstance(raw, bytes) and len(raw) <= MAX_INPUT_BYTES, "bounded admission bytes required")
    contract = input_contract()
    value = strict_json(raw)
    validate_admission(value, contract)
    return {"schema": "en03-joint-thermal-input-seal/1.0.0", "input_contract_sha256": INPUT_CONTRACT_SHA256,
            "admission_file_sha256": hashlib.sha256(raw).hexdigest(),
            "admission_canonical_sha256": digest(value), "admission_id": value["admission_id"]}


def load_input(raw, seal, expected_seal_sha256, decision_time):
    require(isinstance(raw, bytes) and len(raw) <= MAX_INPUT_BYTES, "bounded admission bytes required")
    require(isinstance(expected_seal_sha256, str) and re.fullmatch("[0-9a-f]{64}", expected_seal_sha256) and
            digest(seal) == expected_seal_sha256, "separately trusted input-seal canonical SHA required")
    require(seal["schema"] == "en03-joint-thermal-input-seal/1.0.0" and
            seal["input_contract_sha256"] == INPUT_CONTRACT_SHA256, "input seal contract changed")
    contract = input_contract()
    value = strict_json(raw)
    require(hashlib.sha256(raw).hexdigest() == seal["admission_file_sha256"] and
            digest(value) == seal["admission_canonical_sha256"] and value["admission_id"] == seal["admission_id"],
            "registered raw/canonical admission bytes changed")
    validate_admission(value, contract)
    start = instant(contract["producer_contract"]["start_utc"])
    require(start <= instant(decision_time) <= start + timedelta(seconds=60), "logical selection clock outside information window")
    return value


def source_binding():
    require(Path(native_model.__file__).resolve() == OWNER / "src/energy_orchestration/model.py",
            "unsupported native model import")
    require(hashlib.sha256(Path(__file__).read_bytes()).hexdigest() == IMPLEMENTATION_SHA256,
            "loaded optimizer source changed")
    for name, expected in NATIVE_PINS.items():
        require(hashlib.sha256((OWNER / name).read_bytes()).hexdigest() == expected,
                "frozen native source changed: " + name)
    require((DT, EFF, INITIAL, POWER, STATES, STEP) == (.25, .9, 4, 3., 9, .25),
            "native battery parameters changed")
    return {**NATIVE_PINS, "successors/joint-thermal-dispatch-v1/optimizer.py": IMPLEMENTATION_SHA256}


@dataclass(frozen=True)
class Route:
    cost: Fraction
    states: tuple


@dataclass
class Kernel:
    frames: tuple
    best: dict
    feasible: dict


@dataclass
class Problem:
    hours: tuple
    kernels: tuple
    edges_by_source: tuple


def energy(action):
    """Exactly one quarter-hour of the stored native import power."""
    return Fraction.from_float(float(action.imported)) / 4


def full_service_action(frame, before, after):
    """Native physics plus a hard delivery gate, not an unmet-load penalty."""
    action = transition(frame, before, after)
    require(not validate(frame, before, action), "native physical transition invalid")
    require(abs(frame.load - action.served_critical - action.served_other) <= SERVICE_TOLERANCE_KW,
            "unserved electricity; nominal thermal service is not established")
    return action


def battery_kernel(frames):
    """All start/end battery routes across exactly four quarter-hour frames.

    Local native transition tables are discarded after this block. Only two
    routes per reachable boundary pair are retained, bounding per-case memory.
    """
    require(len(frames) == 4 and all(isinstance(f, Frame) for f in frames), "four native frames required")
    moves = []
    for frame in frames:
        step = {}
        for before in range(STATES):
            choices = []
            for after in range(STATES):
                try:
                    action = full_service_action(frame, before, after)
                except ValueError:
                    continue
                choices.append((after, energy(action)))
            step[before] = choices
        moves.append(step)
    best, feasible = {}, {}
    for initial in range(STATES):
        optimal = {initial: Route(Fraction(0), (initial,))}
        lexical = dict(optimal)
        for step in moves:
            next_optimal, next_lexical = {}, {}
            for source, route in optimal.items():
                for target, cost in step[source]:
                    candidate = Route(route.cost + cost, route.states + (target,))
                    old = next_optimal.get(target)
                    if old is None or (candidate.cost, candidate.states) < (old.cost, old.states):
                        next_optimal[target] = candidate
            for source, route in lexical.items():
                for target, cost in step[source]:
                    candidate = Route(route.cost + cost, route.states + (target,))
                    old = next_lexical.get(target)
                    if old is None or candidate.states < old.states:
                        next_lexical[target] = candidate
            optimal, lexical = next_optimal, next_lexical
        require(set(optimal) == set(lexical), "energy/feasibility kernel coverage differs")
        for target, route in optimal.items():
            best[initial, target] = route
            feasible[initial, target] = lexical[target]
    return Kernel(tuple(frames), best, feasible)


def default_base_frames(hour_index, price, grid_limit):
    """The unchanged v1 known-at-start invented site schedules."""
    result = []
    for quarter in range(4):
        elapsed = hour_index + quarter / 4
        hour = elapsed % 24
        base = 1.8 + .6 * math.sin((hour - 6) * math.pi / 12)
        pv = 3.2 * max(0., math.sin((hour - 6) * math.pi / 12))
        wind = .7 + .4 * math.sin(1.7 * elapsed)
        result.append(Frame(base, pv, wind, price, min(.05, price - .02), grid_limit))
    return tuple(result)


def prepare_problem(hours, base_frames):
    """Algorithm-level API; public registered admission is a separate gate.

    Small manufactured horizons may use this function for exhaustive checks.
    No such fixture is promoted into the registered 48-hour study.
    """
    require(0 < len(hours) == len(base_frames) <= 48, "bounded aligned hourly graph required")
    kernels, by_source = [], []
    for hour, frames in zip(hours, base_frames):
        require(len(frames) == 4, "four base frames per hour required")
        groups = {state: [] for state in range(THERMAL_STATES)}
        hour_kernels, power_cache, identities, pairs = {}, {}, set(), set()
        for edge in hour["edges"]:
            identity = edge["edge_id"]
            require(identity not in identities, "duplicate thermal edge identity")
            identities.add(identity)
            before, after = edge["source_state"], edge["target_state"]
            require(type(before) is int and type(after) is int and
                    0 <= before < THERMAL_STATES and 0 <= after < THERMAL_STATES, "thermal state outside lattice")
            require((before, after) not in pairs, "duplicate thermal state pair")
            pairs.add((before, after))
            require(type(edge["valid"]) is bool, "explicit thermal eligibility required")
            if not edge["valid"]:
                continue
            power = edge["electrical_kw"]
            require(type(power) in (int, float) and math.isfinite(power) and power >= 0,
                    "finite nonnegative thermal electricity required")
            if power not in power_cache:
                loaded = tuple(replace(frame, load=frame.load + power) for frame in frames)
                power_cache[power] = battery_kernel(loaded)
            hour_kernels[identity] = power_cache[power]
            groups[before].append(edge)
        for edges in groups.values():
            edges.sort(key=lambda e: (e["target_state"], e["edge_id"]))
        kernels.append(hour_kernels)
        by_source.append(groups)
    return Problem(tuple(hours), tuple(kernels), tuple(by_source))


def edge_for(problem, hour, before, after):
    matches = [edge for edge in problem.edges_by_source[hour][before] if edge["target_state"] == after]
    require(len(matches) == 1, "selected thermal transition missing or ambiguous")
    return matches[0]


def feasible_seed(problem):
    """Complete joint reachability, with no energy ranking at either scale."""
    reachable = {(0, INITIAL)}
    policies = []
    for hour in reversed(range(len(problem.hours))):
        policy = {}
        for thermal in range(THERMAL_STATES):
            for battery in range(STATES):
                candidates = []
                for edge in problem.edges_by_source[hour][thermal]:
                    kernel = problem.kernels[hour][edge["edge_id"]]
                    for end_battery in range(STATES):
                        route = kernel.feasible.get((battery, end_battery))
                        if route is not None and (edge["target_state"], end_battery) in reachable:
                            key = (edge["target_state"], end_battery, route.states)
                            candidates.append((key, edge, route))
                if candidates:
                    _, edge, route = min(candidates, key=lambda item: item[0])
                    policy[thermal, battery] = (edge, route)
        policies.append(policy)
        reachable = set(policy)
    if (0, INITIAL) not in reachable:
        return None
    return reconstruct(problem, list(reversed(policies)))


def reconstruct(problem, policies):
    thermal, battery = 0, INITIAL
    thermal_path, battery_path, edge_ids = [thermal], [battery], []
    total = Fraction(0)
    for hour, policy in enumerate(policies):
        edge, route = policy[thermal, battery]
        require(route.states[0] == battery and len(route.states) == 5, "incomplete quarter route")
        thermal, battery = edge["target_state"], route.states[-1]
        thermal_path.append(thermal)
        battery_path.extend(route.states[1:])
        edge_ids.append(edge["edge_id"])
        total += route.cost
    require(thermal == 0 and battery == INITIAL, "terminal stocks differ")
    return {"thermal_states": tuple(thermal_path), "battery_states": tuple(battery_path),
            "edge_ids": tuple(edge_ids), "cost": total}


def optimize_joint(problem):
    tail, policies = {(0, INITIAL): Fraction(0)}, []
    for hour in reversed(range(len(problem.hours))):
        costs, policy = {}, {}
        for thermal in range(THERMAL_STATES):
            for battery in range(STATES):
                options = []
                for edge in problem.edges_by_source[hour][thermal]:
                    kernel = problem.kernels[hour][edge["edge_id"]]
                    for end_battery in range(STATES):
                        route = kernel.best.get((battery, end_battery))
                        future = tail.get((edge["target_state"], end_battery))
                        if route is not None and future is not None:
                            key = (route.cost + future, edge["target_state"], end_battery, route.states)
                            options.append((key, edge, route))
                if options:
                    key, edge, route = min(options, key=lambda item: item[0])
                    costs[thermal, battery] = key[0]
                    policy[thermal, battery] = (edge, route)
        policies.append(policy)
        tail = costs
    if (0, INITIAL) not in tail:
        return None
    result = reconstruct(problem, list(reversed(policies)))
    require(result["cost"] == tail[0, INITIAL], "joint Bellman objective differs from selected path")
    return result


def fixed_battery_route(kernel, states):
    require(len(states) == 5, "full quarter battery path required")
    cost = Fraction(0)
    for index, frame in enumerate(kernel.frames):
        try:
            action = full_service_action(frame, states[index], states[index + 1])
        except ValueError:
            return None
        cost += energy(action)
    return Route(cost, tuple(states))


def optimize_thermal_given_battery(problem, battery_path):
    require(len(battery_path) == 4 * len(problem.hours) + 1 and
            battery_path[0] == battery_path[-1] == INITIAL, "complete fixed battery path required")
    tail, policies = {0: Fraction(0)}, []
    for hour in reversed(range(len(problem.hours))):
        costs, policy = {}, {}
        quarter_path = battery_path[hour * 4:hour * 4 + 5]
        for thermal in range(THERMAL_STATES):
            options = []
            for edge in problem.edges_by_source[hour][thermal]:
                future = tail.get(edge["target_state"])
                if future is None:
                    continue
                route = fixed_battery_route(problem.kernels[hour][edge["edge_id"]], quarter_path)
                if route is not None:
                    options.append(((route.cost + future, edge["target_state"], route.states), edge, route))
            if options:
                key, edge, route = min(options, key=lambda item: item[0])
                costs[thermal] = key[0]
                policy[thermal, quarter_path[0]] = (edge, route)
        policies.append(policy)
        tail = costs
    require(0 in tail, "coordinate update lost its feasible seed")
    result = reconstruct(problem, list(reversed(policies)))
    require(result["battery_states"] == tuple(battery_path), "thermal coordinate changed fixed quarter battery path")
    require(result["cost"] == tail[0], "thermal coordinate objective differs")
    return result


def optimize_battery_given_thermal(problem, thermal_path):
    require(len(thermal_path) == len(problem.hours) + 1 and thermal_path[0] == thermal_path[-1] == 0,
            "complete fixed thermal path required")
    tail, policies = {INITIAL: Fraction(0)}, []
    for hour in reversed(range(len(problem.hours))):
        edge = edge_for(problem, hour, thermal_path[hour], thermal_path[hour + 1])
        kernel = problem.kernels[hour][edge["edge_id"]]
        costs, policy = {}, {}
        for battery in range(STATES):
            options = []
            for end_battery in range(STATES):
                route = kernel.best.get((battery, end_battery))
                if route is not None and end_battery in tail:
                    options.append(((route.cost + tail[end_battery], end_battery, route.states), route))
            if options:
                key, route = min(options, key=lambda item: item[0])
                costs[battery] = key[0]
                policy[thermal_path[hour], battery] = (edge, route)
        policies.append(policy)
        tail = costs
    require(INITIAL in tail, "battery coordinate lost its feasible thermal path")
    result = reconstruct(problem, list(reversed(policies)))
    require(result["thermal_states"] == tuple(thermal_path), "battery coordinate changed fixed thermal path")
    require(result["cost"] == tail[INITIAL], "battery coordinate objective differs")
    return result


def compare_algorithms(problem):
    seed = feasible_seed(problem)
    joint = optimize_joint(problem)
    require((seed is None) == (joint is None), "joint feasibility and complete seed search disagree")
    if seed is None:
        return {"feasible": False, "seed": None, "thermal_update": None, "coordinate": None, "joint": None}
    thermal = optimize_thermal_given_battery(problem, seed["battery_states"])
    coordinate = optimize_battery_given_thermal(problem, thermal["thermal_states"])
    require(joint["cost"] <= coordinate["cost"] <= thermal["cost"] <= seed["cost"],
            "exact finite-graph inclusion/coordinate monotonicity failed")
    return {"feasible": True, "seed": seed, "thermal_update": thermal, "coordinate": coordinate, "joint": joint}


def exact_record(value):
    return {"numerator": str(value.numerator), "denominator": str(value.denominator)}


def fraction(value):
    return value if isinstance(value, Fraction) else Fraction.from_float(float(value))


def equipment_cop(mapping, outside, supply):
    """Independent rational bilinear interpolation of the pinned map values."""
    xs, ys, table = mapping["source_c"], mapping["supply_c"], mapping["cop"]
    require(xs[0] <= outside <= xs[-1] and ys[0] <= supply <= ys[-1], "COP extrapolation refused")
    i = next(i for i in range(len(xs) - 1) if outside <= xs[i + 1])
    j = next(j for j in range(len(ys) - 1) if supply <= ys[j + 1])
    a = (fraction(outside) - fraction(xs[i])) / (fraction(xs[i + 1]) - fraction(xs[i]))
    b = (fraction(supply) - fraction(ys[j])) / (fraction(ys[j + 1]) - fraction(ys[j]))
    return ((1 - a) * (1 - b) * fraction(table[i][j]) + (1 - a) * b * fraction(table[i][j + 1]) +
            a * (1 - b) * fraction(table[i + 1][j]) + a * b * fraction(table[i + 1][j + 1]))


def bound_inputs(case):
    """Necessary bounds use pinned physical inputs, not asserted edge labels."""
    plant, scenario = case["plant"], case["scenario"]
    return [{"required_useful_heat_kw": max(Fraction(0), fraction(scenario["conductance_kw_k"]) *
                (20 - fraction(row["outdoor_c"])) - fraction(row["internal_kw"])),
             "cop": equipment_cop(plant["heating"], row["outdoor_c"], scenario["supply_c"])}
            for row in scenario["intervals"]]


def window_bounds(hours, base_frames):
    """Optimistic necessary bounds only, conditional on fixed20C service.

    Initial/final stocks tighten prefix/suffix credits. No whole-horizon net
    inventory credit is granted. Maximum COP includes resistance heating at1.
    Passing a bound proves neither lattice nor continuous feasibility.
    """
    require(len(hours) == len(base_frames), "aligned bound inputs required")
    results = []
    count = len(hours)
    for start in range(count):
        for end in range(start + 1, count + 1):
            frames = [frame for block in base_frames[start:end] for frame in block]
            base = sum((Fraction.from_float(float(frame.load)) / 4 for frame in frames), Fraction(0))
            supply = sum((sum((Fraction.from_float(float(value)) for value in
                              (frame.grid, frame.pv, frame.wind)), Fraction(0)) / 4 for frame in frames), Fraction(0))
            heat = sum((fraction(hour["required_useful_heat_kw"]) for hour in hours[start:end]), Fraction(0))
            cop = max(Fraction(1), *(fraction(hour["cop"]) for hour in hours[start:end]))
            battery_start = Fraction(1 if start == 0 else 2)
            battery_end = Fraction(1 if end == count else 0)
            thermal_start = Fraction(0 if start == 0 else 6)
            thermal_end = Fraction(0)
            battery_credit = Fraction(9, 10) * (battery_start - battery_end)
            thermal_credit = Fraction(19, 20) * (thermal_start - thermal_end)
            lower = base + max(Fraction(0), heat - thermal_credit) / cop
            upper = supply + battery_credit
            margin = lower - upper
            results.append({"start_hour": start, "end_hour": end,
                            "electrical_lower_kwh": float(lower), "electrical_upper_kwh": float(upper),
                            "battery_credit_kwh_e": float(battery_credit), "thermal_credit_kwh_th": float(thermal_credit),
                            "optimistic_COP": float(cop), "margin_kwh_e": float(margin),
                            "violated_beyond_arithmetic_support": margin > Fraction(1, 10 ** 8)})
    return results


def replay_thermal_path(case, path):
    """Carry raw store and zone states through selected commands, without resets.

    The finite planner's integer targets do not silently reinitialize the raw
    numerical state at hourly boundaries. Arithmetic drift is retained and
    checked against the registered physical/service support tolerances.
    """
    plant, scenario = case["plant"], case["scenario"]
    store, temperature = 0., 20.
    trace, issues = [], []
    for index, hour in enumerate(case["hours"]):
        try:
            before, after = path["thermal_states"][index:index + 2]
            edge = next(e for e in hour["edges"] if e["edge_id"] == path["edge_ids"][index])
            require(edge["valid"] is True and (edge["source_state"], edge["target_state"]) == (before, after),
                    "selected thermal edge differs")
            require(abs(store - before) <= 1e-8, "carried store differs from finite source state")
            a = edge["action"]
            require(a["observation_id"] == hour["start_utc"] and a["end_utc"] == hour["end_utc"] and
                    a["supply_c"] == scenario["supply_c"], "selected thermal command clock/setpoint differs")
            old_store, old_t = store, temperature
            charge, discharge = a["charge_kw"], a["discharge_kw"]
            hp, backup = a["heat_kw"], a["backup_kw"]
            require(min(hp, backup, charge, discharge) >= 0 and not (charge and discharge) and
                    hp <= plant["rated_kw"] + 1e-9 and backup <= plant["backup_kw"] + 1e-9 and
                    max(charge, discharge) <= plant["storage_power_kw"] + 1e-9,
                    "selected thermal command capacity/domain failed")
            require(a["cool_kw"] == 0 and a["flow_kg_s"] <= plant["flow_max_kg_s"] + 1e-9 and
                    abs(a["flow_kg_s"] - (hp + backup) / (4.18 * (scenario["supply_c"] - scenario["return_c"]))) <= 1e-8,
                    "selected thermal command flow differs")
            useful = hp + backup + discharge - charge
            cop = float(equipment_cop(plant["heating"], hour["outdoor_c"], scenario["supply_c"]))
            compressor = hp / cop
            auxiliary = plant["control_kw"] + (plant["pump_kw"] + plant["fan_kw"] if hp + backup else 0.)
            power = compressor + backup + auxiliary
            require(abs(power - edge["electrical_kw"]) <= ENERGY_TOLERANCE_KWH, "selected electrical demand differs")
            loss = old_store * plant["loss_per_h"] + charge * (1 - plant["charge_efficiency"]) + discharge * (1 / plant["discharge_efficiency"] - 1)
            store = old_store * (1 - plant["loss_per_h"]) + plant["charge_efficiency"] * charge - discharge / plant["discharge_efficiency"]
            c, h = scenario["capacitance_kwh_k"], scenario["conductance_kw_k"]
            decay = math.exp(-h / c)
            equilibrium = hour["outdoor_c"] + (hour["internal_kw"] + useful) / h
            temperature = equilibrium + (old_t - equilibrium) * decay
            environment = h * (hour["outdoor_c"] - equilibrium) - c * (old_t - equilibrium) * (1 - decay)
            zone_residual = c * (temperature - old_t) - (hour["internal_kw"] + useful + environment)
            store_residual = math.fsum((hp + backup, -useful, -(store - old_store), -loss))
            free_equilibrium = hour["outdoor_c"] + hour["internal_kw"] / h
            free = free_equilibrium + (old_t - free_equilibrium) * decay
            required = max(0., (20 - free) / (-math.expm1(-h / c) / h))
            shortfall = max(0., required - useful)
            require(-1e-8 <= store <= 6 + 1e-8 and abs(store - after) <= 1e-8, "carried store target/domain failed")
            require(abs(temperature - 20) <= 1e-8 and shortfall <= 1e-6 and
                    abs(zone_residual) <= 1e-8 and abs(store_residual) <= 1e-8, "carried thermal service/conservation failed")
            trace.append({"hour_index": index, "edge_id": edge["edge_id"], "action": a,
                          "target_source_state": before, "target_next_state": after,
                          "raw_store_before_kwh": old_store, "raw_store_after_kwh": store,
                          "temperature_before_c": old_t, "temperature_after_c": temperature,
                          "useful_heat_kw": useful, "required_heat_kw": required, "shortfall_kwh": shortfall,
                          "electrical_kw": edge["electrical_kw"], "recomputed_electrical_kw": power,
                          "ambient_heat_kw": hp - compressor, "auxiliary_rejected_heat_kw": auxiliary,
                          "store_loss_kwh": loss, "environment_exchange_kwh": environment,
                          "store_residual_kwh": store_residual, "zone_residual_kwh": zone_residual})
        except Exception as exc:
            issues.append({"hour_index": index, "type": type(exc).__name__, "reason": str(exc)})
            break
    complete = len(trace) == len(case["hours"])
    if complete and (abs(store) > 1e-6 or abs(scenario["capacitance_kwh_k"] * (temperature - 20)) > 1e-6):
        issues.append({"location": "terminal", "reason": "thermal terminal stocks differ"})
    return {"valid": complete and not issues, "trace": trace, "issues": issues,
            "computed_hours": len(trace), "uncomputed_hours": len(case["hours"]) - len(trace),
            "terminal_store_error_kwh": store if complete else None,
            "terminal_zone_energy_error_kwh": scenario["capacitance_kwh_k"] * (temperature - 20) if complete else None}


def execute_path(case, problem, path, arm, grid_limit):
    """Native independent execution gate; incomplete paths receive no score."""
    thermal = replay_thermal_path(case, path)
    result = {"scenario_id": case["scenario_id"], "arm": arm, "grid_limit_kw": grid_limit,
              "physical_asset_id": case["physical_asset_id"], "status": "thermal_replay_failed",
              "scheduled_slots": len(problem.hours) * 4, "executed_slots": 0,
              "thermal_path": list(path["thermal_states"]), "battery_path": list(path["battery_states"]),
              "edge_ids": list(path["edge_ids"]), "selected_objective_kwh": float(path["cost"]),
              "selected_objective_exact": exact_record(path["cost"]), "thermal_replay": thermal,
              "ledger": [], "score": None, "integrated_service_valid": False}
    if not thermal["valid"]:
        return result
    frames = []
    for hour, edge_id in enumerate(path["edge_ids"]):
        frames.extend(problem.kernels[hour][edge_id].frames)
    start = case["hours"][0]["start_utc"]
    scenario = Scenario(case["scenario_id"] + "/" + arm, start, tuple(frames), tuple(frames), start,
                        "known-invented-scheduled-input")
    simulator = Simulator(scenario)
    ledger = result["ledger"]
    for index, frame in enumerate(frames):
        try:
            require(simulator.state == path["battery_states"][index], "carried quarter battery state differs")
            action = full_service_action(frame, simulator.state, path["battery_states"][index + 1])
            require(not validate(frame, simulator.state, action, final=index == len(frames) - 1), "execution proposal invalid")
            execution = simulator.step(arm + "/" + str(index), simulator.observe(), action)
            hour = index // 4
            ledger.append({"slot": index, "start_utc": execution["observation"]["observed_at"],
                           "thermal_hour": hour, "thermal_edge_id": path["edge_ids"][hour],
                           "frame": asdict(frame), "action": execution["executed_action"],
                           "state_before_kwh": execution["state_before"] * STEP,
                           "state_after_kwh": execution["state_after"] * STEP,
                           "metrics": execution["metrics"],
                           "raw_proposal": execution["raw_proposal"], "fallback": execution["fallback"],
                           "rejection_reasons": execution["rejection_reasons"],
                           "thermal_requested_kw": case["hours"][hour]["edges"][
                               path["thermal_states"][hour] * 7 + path["thermal_states"][hour + 1]]["electrical_kw"]})
            require(not execution["fallback"], "unplanned fallback invalidates selected path")
        except Exception as exc:
            result.update(status="execution_failed", failed_at_slot=index,
                          failure={"type": type(exc).__name__, "reason": str(exc)}, executed_slots=len(ledger))
            if len(simulator.ledger) > len(ledger):
                result["native_failure_ledger"] = list(simulator.ledger)
            return result
    score = None
    try:
        native_score = simulator.score()
        # Retain native per-step formulas; explicit fsum accumulation makes this
        # successor independent of Python's version-dependent built-in float sum.
        score = {key: math.fsum(row["metrics"][key] for row in ledger) for key in ledger[0]["metrics"]}
        score.update(decisions=len(ledger), fallbacks=0, terminal_state_kwh=simulator.state * STEP,
                     external_infeasibility_intervals=0)
        require(all(abs(score[key] - native_score[key]) <= ENERGY_TOLERANCE_KWH for key in score),
                "stable native-metric accumulation differs beyond arithmetic support")
        exact = sum((Fraction.from_float(row["action"]["imported"]) / 4 for row in ledger), Fraction(0))
        require(exact == path["cost"], "executed import functional differs from selected objective")
        require(score["terminal_state_kwh"] == INITIAL * STEP, "strict terminal battery stock differs")
        if len(ledger) > 96:
            require(ledger[95]["state_after_kwh"] == ledger[96]["state_before_kwh"], "midnight battery reset")
        quarter_heat = math.fsum(row["thermal_requested_kw"] / 4 for row in ledger)
        hourly_heat = math.fsum(row["electrical_kw"] for row in thermal["trace"])
        require(abs(quarter_heat - hourly_heat) <= 1e-8, "hour/quarter thermal electricity differs")
    except Exception as exc:
        result.update(status="post_execution_validation_failed", executed_slots=len(ledger), diagnostic_score=score,
                      failure={"type": type(exc).__name__, "reason": str(exc)})
        return result
    result.update(status="completed", executed_slots=len(ledger), score=score,
                  score_accumulation="math.fsum of unchanged native interval metrics; original source/studies unchanged",
                  integrated_service_valid=True, thermal_electrical_kwh=hourly_heat,
                  event_grid_peak_kw=max(row["action"]["imported"] for row in ledger[72:80]) if len(ledger) >= 80 else None,
                  recovery_grid_import_kwh=math.fsum(row["metrics"]["imported_kwh"] for row in ledger[80:176]) if len(ledger) >= 176 else None,
                  full_horizon_grid_peak_kw=max(row["action"]["imported"] for row in ledger))
    return result


def path_summary(path):
    return {"thermal_states": list(path["thermal_states"]), "battery_states": list(path["battery_states"]),
            "edge_ids": list(path["edge_ids"]), "imported_kwh": float(path["cost"]),
            "imported_exact": exact_record(path["cost"])}


def evaluate_registered(raw, seal, expected_seal_sha256, decision_time, protocol, progress=None):
    """Execute each registered condition once; retain infeasibility and errors.

    A trusted seal must come from the actual reviewed EN05 handoff. Source/data
    hashes do not authenticate authorship. This function does not import EN04/05.
    Optional progress reports are outside scientific output and cannot affect
    the finite selection, its information set or the stopping rule.
    """
    sources = source_binding()
    value = load_input(raw, seal, expected_seal_sha256, decision_time)
    require(protocol["schema"] == VERSION and protocol["input_contract_sha256"] == INPUT_CONTRACT_SHA256 and
            protocol["registered_scenarios"] == [c["scenario_id"] for c in value["cases"]] and
            protocol["grid_limits_kw"] == [4., 2.] and protocol["arms"] == ["coordinate_one_sweep", "joint"],
            "registered dispatch protocol differs")
    rows, conditions, pairs = [], [], []
    def notify(message):
        if progress:
            try:
                progress(message)
            except Exception:
                pass  # Reporting failure cannot change the registered selection.
    for case in value["cases"]:
        for grid in protocol["grid_limits_kw"]:
            notify({"scenario_id": case["scenario_id"], "grid_limit_kw": grid, "state": "processing"})
            common = {"scenario_id": case["scenario_id"], "grid_limit_kw": grid,
                      "shared_feasibility": None, "bounds": None, "status": "algorithm_error"}
            pair = {"scenario_id": case["scenario_id"], "grid_limit_kw": grid,
                    "eligible": False, "import_reduction_kwh": None, "import_reduction_exact": None}
            current = []
            problem = None
            try:
                base = tuple(default_base_frames(i, hour["price_eur_kwh"], grid) for i, hour in enumerate(case["hours"]))
                common["bounds"] = window_bounds(bound_inputs(case), base)
                violated = [b for b in common["bounds"] if b["violated_beyond_arithmetic_support"]]
                common["violated_bound_windows"] = len(violated)
                problem = prepare_problem(case["hours"], base)
                selection = compare_algorithms(problem)
                common["shared_feasibility"] = selection["feasible"]
                if not selection["feasible"]:
                    common.update(status="complete_finite_graph_infeasible",
                                  interpretation="Common finite search failed; both arms lack a feasible seed. No arm-relative feasibility gain.",
                                  conditional_energy_bound_violated=bool(violated),
                                  physical_impossibility="not established; bounds apply only to the declared fixed-service model")
                    for arm in protocol["arms"]:
                        current.append({"scenario_id": case["scenario_id"], "grid_limit_kw": grid, "arm": arm,
                                        "status": "finite_graph_infeasible", "integrated_service_valid": False,
                                        "scheduled_slots": 192, "executed_slots": 0, "score": None,
                                        "reason": "No complete joint path on declared lattice; no dispatch or partial service fabricated."})
                else:
                    common.update(seed=path_summary(selection["seed"]), thermal_coordinate=path_summary(selection["thermal_update"]))
                    require(not violated, "selected feasible path contradicts an optimistic necessary energy bound")
                    for key, arm in (("coordinate", "coordinate_one_sweep"), ("joint", "joint")):
                        current.append(execute_path(case, problem, selection[key], arm, grid))
                    eligible = all(r["integrated_service_valid"] for r in current)
                    common["status"] = "selected_paths_executed" if eligible else "selected_path_replay_failed"
                    if eligible:
                        coordinate, joint = current
                        gap = selection["coordinate"]["cost"] - selection["joint"]["cost"]
                        pair.update(eligible=True, import_reduction_kwh=float(gap), import_reduction_exact=exact_record(gap),
                                    strict_stored_weight_improvement=gap > 0,
                                    strict_beyond_arithmetic_support=gap > Fraction(1, 10 ** 8),
                                    event_peak_reduction_kw=coordinate["event_grid_peak_kw"] - joint["event_grid_peak_kw"],
                                    post_event_24h_import_difference_kwh=joint["recovery_grid_import_kwh"] - coordinate["recovery_grid_import_kwh"],
                                    native_cost_objective_reduction=coordinate["score"]["objective"] - joint["score"]["objective"])
                        terms = {"thermal_electricity": coordinate["thermal_electrical_kwh"] - joint["thermal_electrical_kwh"],
                                 "battery_conversion_loss": coordinate["score"]["conversion_loss_kwh"] - joint["score"]["conversion_loss_kwh"],
                                 "plain_export": coordinate["score"]["exported_kwh"] - joint["score"]["exported_kwh"],
                                 "curtailment": coordinate["score"]["curtailed_kwh"] - joint["score"]["curtailed_kwh"]}
                        pair["grid_energy_difference_terms_kwh"] = terms
                        pair["difference_balance_residual_kwh"] = float(gap) - math.fsum(terms.values())
                        require(abs(pair["difference_balance_residual_kwh"]) <= ENERGY_TOLERANCE_KWH,
                                "matched import difference does not close its energy decomposition")
            except Exception as exc:
                common.update(status="algorithm_or_execution_error", failure={"type": type(exc).__name__, "reason": str(exc)})
                common["failed_comparison_diagnostics"] = pair
                pair = {"scenario_id": case["scenario_id"], "grid_limit_kw": grid, "eligible": False,
                        "import_reduction_kwh": None, "import_reduction_exact": None}
                present = {r["arm"] for r in current}
                for arm in protocol["arms"]:
                    if arm not in present:
                        current.append({"scenario_id": case["scenario_id"], "grid_limit_kw": grid, "arm": arm,
                                        "status": "algorithm_or_execution_error", "integrated_service_valid": False,
                                        "scheduled_slots": 192, "executed_slots": 0, "score": None,
                                        "failure": common["failure"]})
            finally:
                problem = None
            rows.extend(current)
            conditions.append(common)
            pairs.append(pair)
            notify({"scenario_id": case["scenario_id"], "grid_limit_kw": grid, "state": common["status"]})
    require(len(rows) == 12 and len(conditions) == len(pairs) == 6, "registered condition/row denominator changed")
    result = {"schema": VERSION, "protocol_sha256": digest(protocol), "source_binding": sources,
              "input_contract_sha256": INPUT_CONTRACT_SHA256, "input_seal_canonical_sha256": expected_seal_sha256,
              "admission_id": value["admission_id"], "admission_file_sha256": hashlib.sha256(raw).hexdigest(),
              "logical_selection_time": decision_time,
              "clock_semantics": "Explicit logical replay clock, not current-calendar operating authorization.",
              "scheduled_rows": 12, "processed_rows": len(rows), "scheduled_dispatch_slots": 2304,
              "executed_dispatch_slots": sum(row["executed_slots"] for row in rows),
              "full_service_rows": sum(row["integrated_service_valid"] for row in rows),
              "finite_graph_infeasible_rows": sum(row["status"] == "finite_graph_infeasible" for row in rows),
              "error_conditions": sum(c["status"] in ("algorithm_or_execution_error", "selected_path_replay_failed") for c in conditions),
              "conditions": conditions, "rows": rows, "paired_comparisons": pairs,
              "evidence_class": "simulated", "empirical_validation": False, "new_measurements": 0,
              "new_independent_confirmatory_units": 0, "control_authority": "none",
              "interpretation": "Identical import-energy objective and hard service/stocks; shared seed grants common feasibility. Weak joint dominance follows search inclusion, not empirical discovery. Strict gaps are exploratory model outcomes; no continuous-plant optimality, forecast accuracy, physical qualification or renewable-origin export claim."}
    result["run_id"] = digest(result)
    return result
