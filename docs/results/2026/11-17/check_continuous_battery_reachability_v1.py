"""Independent short-horizon oracle for continuous battery reachability.

Enumerate complete thermal paths, then use forward symbolic prefix bounds to
derive each path's admissible initial energies. No backward preimage routine
is borrowed. No registered48h condition is solved or native Simulator executed.
"""

import argparse
from dataclasses import dataclass, asdict
from fractions import Fraction as F
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

OWNER = Path(__file__).resolve().parents[4]
TARGET = OWNER/"successors/continuous-battery-feasibility-v1/reachability.py"
ETA, DT, CAPACITY, TERMINAL = F.from_float(.9), F(1, 4), F(2), F(1)


def require(value, reason):
    if not value:
        raise AssertionError(reason)


@dataclass(frozen=True)
class Frame:
    load: object = F(1)
    pv: object = F(0)
    wind: object = F(0)
    buy: object = F(3, 25)
    sell: object = F(1, 20)
    grid: object = F(2)


def increment(frame):
    # Bus convention opposite to production code: u=charge-discharge.
    load, renewables, grid = F(frame.load), F(frame.pv)+F(frame.wind), F(frame.grid)
    u_low = max(F(-3), -load-grid)
    u_high = min(F(3), grid+renewables-load)
    if u_low > u_high:
        return None
    energy = lambda u: DT*ETA*u if u >= 0 else DT*u/ETA
    return energy(u_low), energy(u_high)


def initial_range(frames):
    """Forward-prefix symbolic projection, independently derived.

    At prefix i, reachable energy is [max(L_i,e+A_i),min(U_i,e+B_i)].
    Each prefix must be nonempty; final energy is exactly1. This yields an
    interval of admissible initial e without using any backward preimages.
    """
    if not frames:
        return TERMINAL, TERMINAL
    a = b = F(0)
    lower_e, upper_e = F(0), CAPACITY
    lower_constant = upper_constant = None
    for frame in frames:
        bounds = increment(frame)
        if bounds is None:
            return None
        low, high = bounds
        a, b = a+low, b+high
        lower_constant = F(0) if lower_constant is None else max(F(0), lower_constant+low)
        upper_constant = CAPACITY if upper_constant is None else min(CAPACITY, upper_constant+high)
        if lower_constant > upper_constant:
            return None
        lower_e, upper_e = max(lower_e, lower_constant-b), min(upper_e, upper_constant-a)
        if lower_e > upper_e:
            return None
    if not lower_constant <= TERMINAL <= upper_constant:
        return None
    lower_e, upper_e = max(lower_e, TERMINAL-b), min(upper_e, TERMINAL-a)
    return (lower_e, upper_e) if lower_e <= upper_e else None


def forward_probe(frames, energy):
    lo = hi = energy
    for frame in frames:
        bounds = increment(frame)
        if bounds is None:
            return False
        low, high = bounds
        lo, hi = max(F(0), lo+low), min(CAPACITY, hi+high)
        if lo > hi:
            return False
    return lo <= TERMINAL <= hi


def union(intervals):
    result = []
    for lo, hi in sorted(set(intervals)):
        if result and lo <= result[-1][1]:
            result[-1] = result[-1][0], max(result[-1][1], hi)
        else:
            result.append((lo, hi))
    return tuple(result)


def complete_paths(blocks, index, source):
    if index == len(blocks):
        return [()] if source == 0 else []
    result = []
    for edge, frames in blocks[index]:
        if edge["source_state"] == source:
            for suffix in complete_paths(blocks, index+1, edge["target_state"]):
                result.append(tuple(frames)+suffix)
    return result


def witness_check(blocks, witness):
    states, thermal, edge_ids = witness["battery_energy_kwh"], witness["thermal_states"], witness["edge_ids"]
    require(len(states) == 4*len(blocks)+1 and states[0] == states[-1] == 1 and
            len(thermal) == len(blocks)+1 and thermal[0] == thermal[-1] == 0,
            "complete witness/terminal denominator differs")
    require(len(witness["quarters"]) == 4*len(blocks), "incomplete witness actions")
    for hour, block in enumerate(blocks):
        matches = [(e, f) for e, f in block if e["edge_id"] == edge_ids[hour] and
                   (e["source_state"], e["target_state"]) == tuple(thermal[hour:hour+2])]
        require(len(matches) == 1, "witness switched thermal edge/identity")
        edge, frames = matches[0]
        for quarter, frame in enumerate(frames):
            index = 4*hour+quarter
            before, after = states[index:index+2]
            record = witness["quarters"][index]
            require(0 <= before <= 2 and 0 <= after <= 2 and record["slot"] == index and
                    record["thermal_edge_id"] == edge["edge_id"] and record["frame"] == asdict(frame),
                    "witness chronology/frame/capacity differs")
            delta = after-before
            charge, discharge = (max(F(0), delta)/(DT*ETA), max(F(0), -delta)*ETA/DT)
            load, pv, wind, grid = map(F, (frame.load, frame.pv, frame.wind, frame.grid))
            net = load+charge-pv-wind-discharge
            imported, exported = max(F(0), net), min(max(F(0), -net), grid)
            curtailed = max(F(0), -net-exported)
            expected = {"charge_kw": charge, "discharge_kw": discharge, "imported_kw": imported,
                        "exported_kw": exported, "curtailed_kw": curtailed}
            require(record["action"] == expected and max(charge, discharge) <= 3 and imported <= grid and
                    curtailed <= pv+wind and not(charge and discharge), "exact full-service bus witness differs")
            require(pv+wind+imported+discharge == load+charge+exported+curtailed and
                    after-before == DT*(ETA*charge-discharge/ETA), "exact witness conservation differs")


def edge(hour, before, after, frames):
    return ({"source_state": before, "target_state": after, "valid": True,
             "edge_id": f"authored:{hour}:{before}:{after}"}, tuple(frames))


def fixtures():
    hold = Frame(F(0), F(0), grid=F(0))
    force = Frame(F(3), F(0), grid=F(0))
    pv = Frame(F(0), F(3), grid=F(0))
    gap = [[edge(0, 0, 1, (force, hold, hold, hold)), edge(0, 0, 2, (hold,)*4)],
           [edge(1, 1, 0, (hold,)*4), edge(1, 2, 0, (hold,)*4)]]
    clipping = [[edge(0, 0, 0, (force, force, pv, pv))],
                [edge(1, 0, 0, (pv, hold, hold, hold))]]
    coarse = [[edge(0, 0, 0, (Frame(F(0), F(1, 2), grid=F(0)),
                              Frame(F(3, 10), F(0), grid=F(0)), hold, hold))]]
    patterns = [Frame(F(1)), Frame(F(3)), pv, hold, Frame(F(2), F(1), grid=F(1)),
                Frame(F(5)), Frame(F(6))]
    dynamic = []
    for hour in range(3):
        block = []
        for source in range(3):
            for target in range(3):
                frames = (Frame(F(1)),)*4 if source == target == 0 else tuple(
                    patterns[(hour+source*2+target+i) % len(patterns)] for i in range(4))
                block.append(edge(hour, source, target, frames))
        dynamic.append(block)
    return {"disconnected_singletons": gap, "intermediate_capacity": clipping,
            "continuous_not_lattice": coarse, "dynamic_three_hour": dynamic}


def verify(module):
    require((module.CAPACITY, module.INITIAL, module.POWER, module.DT, module.EFF) ==
            (CAPACITY, TERMINAL, F(3), DT, ETA), "declared rational physical coefficients differ")
    all_fixtures = fixtures()
    checked_layers = paths_checked = probes = witness_quarters = 0
    summaries = {}
    for name, blocks in all_fixtures.items():
        result = module.solve(blocks)
        for index in range(len(blocks)+1):
            for source in range(7):
                ranges = []
                for frames in complete_paths(blocks, index, source):
                    interval = initial_range(frames)
                    paths_checked += 1
                    for initial in (F(i, 8) for i in range(17)):
                        in_range = interval is not None and interval[0] <= initial <= interval[1]
                        require(forward_probe(frames, initial) == in_range, "symbolic prefix/forward probe differs")
                        probes += 1
                    if interval is not None:
                        ranges.append(interval)
                expected = union(ranges)
                require(result["layers"][index][source] == expected, "backward union differs from forward complete-path projection")
                checked_layers += 1
        feasible = any(lo <= 1 <= hi for lo, hi in result["layers"][0][0])
        require(result["status"] == ("continuous_battery_feasible" if feasible else "continuous_battery_infeasible"),
                "initial membership/status differs")
        if feasible:
            witness_check(blocks, result["witness"])
            witness_quarters += len(result["witness"]["quarters"])
        else:
            require(result["witness"] is None, "infeasible outcome invented a witness")
        summaries[name] = {"hours": len(blocks), "status": result["status"],
                           "initial_components": len(result["layers"][0][0])}
    gap = module.solve(all_fixtures["disconnected_singletons"])["layers"][0][0]
    shift = 3*DT/ETA
    require(gap == ((F(1), F(1)), (1+shift, 1+shift)) and
            not module.contains(gap, 1+shift/2), "disconnected gap was filled or singleton lost")
    require(summaries["intermediate_capacity"]["status"] == "continuous_battery_infeasible", "quarter clipping fixture did not refuse")
    hold = Frame(F(0), F(0), grid=F(0))
    require(increment(hold) == (0, 0) and module.delta_bounds(hold) == (0, 0), "renewable curtailment allowed battery dumping")
    # Retained resource/reconstruction failures must not become infeasibility.
    budget = module.MAX_COMPONENTS
    try:
        module.MAX_COMPONENTS = 1
        result = module.solve(all_fixtures["disconnected_singletons"])
    finally:
        module.MAX_COMPONENTS = budget
    require(result["status"] == "reachability_error" and "budget" in result["failure"]["reason"], "component limit mislabeled infeasibility")
    original = module.selected_action
    called = 0
    def fail_third(*args):
        nonlocal called
        called += 1
        if called == 3:
            raise ArithmeticError("independent authored third-quarter fault")
        return original(*args)
    try:
        module.selected_action = fail_third
        result = module.solve([[edge(0, 0, 0, (Frame(),)*4)]])
    finally:
        module.selected_action = original
    require(result["status"] == "witness_error" and len(result["witness"]["quarters"]) == 2 and
            len(result["witness"]["battery_energy_kwh"]) == 3 and
            result["failure"]["reason"] == "independent authored third-quarter fault", "partial witness/cause was lost")
    result = module.solve([[edge(0, 0, 0, (Frame(),)*3)]])
    require(result["status"] == "reachability_error", "wrong quarter count became a physical/feasible result")
    return {"status": "PASS", "fixture_summaries": summaries, "complete_suffix_paths": paths_checked,
            "symbolic_prefix_vs_direct_forward_membership_probes": probes,
            "time_thermal_layers_compared": checked_layers, "exact_witness_quarters": witness_quarters,
            "closed_singletons_and_disconnected_gap": True, "resource_limit_and_partial_cause_retention": True,
            "invalid_quarter_count_refused": True}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--expected-source-sha256", required=True)
    args = parser.parse_args()
    raw = TARGET.read_bytes()
    expected = hashlib.sha256(raw).hexdigest()
    require(args.expected_source_sha256 == expected, "reviewed analyzer source changed")
    spec = importlib.util.spec_from_file_location("_reviewed_continuous_battery_analyzer", TARGET)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    exec(compile(raw, str(TARGET), "exec"), module.__dict__)
    result = verify(module)
    require(hashlib.sha256(TARGET.read_bytes()).hexdigest() == expected, "analyzer changed during review")
    result.update(schema_version="continuous-battery-independent-oracle/1.0.0", analyzer_sha256=expected,
        checker_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        battery_efficiency_exact={"numerator": str(ETA.numerator), "denominator": str(ETA.denominator)},
        registered_48h_conditions_executed=0, native_simulator_execution=False, source_copies=0,
        imported_native_or_thermal_modules=[name for name in sys.modules if name.startswith(
            ("energy_orchestration", "thermal_efficiency", "demand_flexibility"))],
        new_measurements=0, physical_validation=False,
        limits=["Exact continuous-inventory algebra with native binary64 coefficients on an authored finite thermal graph; no48h conclusion or native integer-state execution.",
                "Forward complete-path prefix projection checks backward unions; full main infeasibility is not independently re-solved here.",
                "Feasibility is conditional on the stated discrete-time model, not continuous thermal or physical plant capability."])
    print(json.dumps(result, sort_keys=True, allow_nan=False))


if __name__ == "__main__":
    main()
