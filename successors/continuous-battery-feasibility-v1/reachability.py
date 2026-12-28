"""Exact continuous-inventory feasibility on the unchanged finite thermal graph.

Only battery inventory quantization is relaxed. Quarter-hour time, capacity,
power, efficiency, full service and terminal stocks remain fixed. Closed
interval unions are retained; gaps are never filled by a convex hull.
"""

from dataclasses import asdict, replace
from fractions import Fraction
from functools import lru_cache
import hashlib
import importlib.util
import json
from pathlib import Path
import sys


VERSION = "en03-continuous-battery-feasibility/1.0.0"
HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PREDECESSOR_SHA = "567a325d9f558781795fa1d33488adad2b4d5d7f6d2702e8a63b65aca7923e7a"
ADMISSION_SHA = "934e7d074f9fa29bf32d0ba1d9c728e27f7173fbbc0d9050e04d964f1fd71ec2"
FINITE_STUDY_SHA = "280171031213d53cccff2e4e8bb1c01d8835dfd614dbc66628a7e89d5917edd5"
SEAL_SHA = "3355880868f03baed70cca2d52287540080bd32f7e20eea4d783f3fc85b32898"
CAPACITY = Fraction(2)
INITIAL = Fraction(1)
POWER = Fraction(3)
DT = Fraction(1, 4)
# Exact value of the unchanged native binary64 coefficient, not rounded 9/10.
EFF = Fraction.from_float(.9)
MAX_COMPONENTS = 10_000


def require(ok, message):
    if not ok:
        raise ValueError(message)


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


IMPLEMENTATION_SHA = sha(Path(__file__).read_bytes())


def encode(value):
    return {"numerator": str(value.numerator), "denominator": str(value.denominator)}


def number(value):
    return value if isinstance(value, Fraction) else Fraction(value)


def intervals_record(intervals):
    return [[encode(lo), encode(hi)] for lo, hi in intervals]


def merge(intervals):
    result = []
    for lo, hi in sorted(intervals):
        require(isinstance(lo, Fraction) and isinstance(hi, Fraction) and 0 <= lo <= hi <= CAPACITY,
                "closed capacity-confined rational interval required")
        if result and lo <= result[-1][1]:
            result[-1] = (result[-1][0], max(hi, result[-1][1]))
        else:
            result.append((lo, hi))
    require(len(result) <= MAX_COMPONENTS, "interval component budget exceeded; not an infeasibility proof")
    return tuple(result)


def contains(intervals, energy):
    return any(lo <= energy <= hi for lo, hi in intervals)


def delta_bounds(frame):
    """All full-service battery increments for one held-power quarter-hour.

    b = discharge - charge. Import cap gives b >= load-generation-grid.
    Curtailment <= generation additionally gives b <= load+grid. The latter
    prevents battery energy being destroyed as fictitious renewable curtailment.
    """
    load, generation, grid = (number(frame.load), number(frame.pv) + number(frame.wind), number(frame.grid))
    require(min(load, generation, grid) >= 0, "nonnegative frame required")
    low = max(-POWER, load - generation - grid)
    high = min(POWER, load + grid)
    if low > high:
        return None

    def delta(power):
        return -DT * power / EFF if power >= 0 else -DT * EFF * power

    return delta(high), delta(low)


def preimage(intervals, bounds):
    if bounds is None:
        return ()
    lower, upper = bounds
    require(lower <= upper, "ordered increment interval required")
    result = []
    for lo, hi in intervals:
        before_lo, before_hi = max(Fraction(0), lo - upper), min(CAPACITY, hi - lower)
        if before_lo <= before_hi:
            result.append((before_lo, before_hi))
    return merge(result)


def edge_suffixes(frames, target):
    require(len(frames) == 4, "exactly four loaded quarter-hour frames required")
    layers = [target]
    for frame in reversed(frames):
        layers.append(preimage(layers[-1], delta_bounds(frame)))
    return tuple(reversed(layers))


def selected_action(frame, before, after):
    """Exact model witness; this is not a native lattice Simulator action."""
    require(0 <= before <= CAPACITY and 0 <= after <= CAPACITY, "battery capacity")
    change = after - before
    charge = max(Fraction(0), change / (DT * EFF))
    discharge = max(Fraction(0), -change * EFF / DT)
    require(max(charge, discharge) <= POWER, "battery power")
    load, pv, wind, grid = map(number, (frame.load, frame.pv, frame.wind, frame.grid))
    net = load + charge - pv - wind - discharge
    imported, exported = max(net, 0), min(max(-net, 0), grid)
    curtailed = max(-net - exported, 0)
    require(imported <= grid and curtailed <= pv + wind, "full service or curtailment bound")
    require(pv + wind + imported + discharge == load + charge + exported + curtailed, "site balance")
    require(after - before == DT * (EFF * charge - discharge / EFF), "battery balance")
    return {"charge_kw": charge, "discharge_kw": discharge, "imported_kw": imported,
            "exported_kw": exported, "curtailed_kw": curtailed}


def solve(blocks):
    """Backward closed-union reachability and lexicographic feasible witness.

    blocks[h] contains (edge, four loaded frames). All valid input edges are
    retained, including ones with no feasible electrical trajectory. A component
    budget failure raises and cannot be relabeled as finite infeasibility.
    """
    require(0 < len(blocks) <= 48, "bounded nonempty horizon required")
    layers = [{s: () for s in range(7)} for _ in range(len(blocks) + 1)]
    layers[-1][0] = ((INITIAL, INITIAL),)
    processed = []
    try:
        for hour in reversed(range(len(blocks))):
            by_source = {s: [] for s in range(7)}
            for edge, frames in blocks[hour]:
                suffix = edge_suffixes(frames, layers[hour + 1][edge["target_state"]])
                by_source[edge["source_state"]].extend(suffix[0])
            layers[hour] = {s: merge(by_source[s]) for s in range(7)}
            processed.append(hour)
    except Exception as exc:
        return {"status": "reachability_error", "failure": {"type": type(exc).__name__, "reason": str(exc)},
                "processed_backward_hours": processed, "layers": layers, "witness": None}
    result = {"status": "continuous_battery_infeasible", "processed_backward_hours": processed,
              "layers": layers, "witness": None}
    if not contains(layers[0][0], INITIAL):
        return result
    witness = {"thermal_states": [0], "edge_ids": [], "battery_energy_kwh": [INITIAL], "quarters": []}
    result["witness"] = witness
    thermal, energy = 0, INITIAL
    try:
        for hour, block in enumerate(blocks):
            options = sorted((pair for pair in block if pair[0]["source_state"] == thermal),
                             key=lambda pair: (pair[0]["target_state"], pair[0]["edge_id"]))
            selected = None
            for edge, frames in options:
                suffixes = edge_suffixes(frames, layers[hour + 1][edge["target_state"]])
                if contains(suffixes[0], energy):
                    selected = edge, frames, suffixes
                    break
            require(selected is not None, "reachable state lost during reconstruction")
            edge, frames, suffixes = selected
            witness["edge_ids"].append(edge["edge_id"])
            witness["thermal_states"].append(edge["target_state"])
            for quarter, frame in enumerate(frames):
                lower, upper = delta_bounds(frame)
                choices = [max(lo, energy + lower) for lo, hi in suffixes[quarter + 1]
                           if max(lo, energy + lower) <= min(hi, energy + upper)]
                require(choices, "reachable quarter lost during reconstruction")
                after = min(choices)
                action = selected_action(frame, energy, after)
                witness["quarters"].append({"slot": 4 * hour + quarter, "thermal_edge_id": edge["edge_id"],
                                           "frame": asdict(frame), "action": action})
                witness["battery_energy_kwh"].append(after)
                energy = after
            thermal = edge["target_state"]
        require(thermal == 0 and energy == INITIAL, "strict terminal stock")
    except Exception as exc:
        result.update(status="witness_error", failure={"type": type(exc).__name__, "reason": str(exc)})
        return result
    result["status"] = "continuous_battery_feasible"
    return result


@lru_cache(maxsize=1)
def predecessor():
    path = OWNER / "successors/joint-thermal-dispatch-v1/optimizer.py"
    require(sha(path.read_bytes()) == PREDECESSOR_SHA, "predecessor source changed")
    name = "_en03_pinned_finite_thermal_v1"
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    module.input_contract()
    require((module.DT, module.EFF, module.POWER) == (float(DT), float(EFF), float(POWER)),
            "native physical coefficients changed")
    return module


def evaluate(raw, seal, seal_sha, clock, finite_raw, protocol):
    require(sha(raw) == ADMISSION_SHA and sha(finite_raw) == FINITE_STUDY_SHA, "registered input bytes changed")
    require(sha(Path(__file__).read_bytes()) == IMPLEMENTATION_SHA, "loaded reachability source changed")
    require(sha((OWNER / "successors/joint-thermal-dispatch-v1/optimizer.py").read_bytes()) == PREDECESSOR_SHA,
            "loaded predecessor source changed")
    require(protocol["schema"] == VERSION and protocol["scenarios"] == ["heating-mild", "heating-cold", "heating-warm"]
            and protocol["grid_limits_kw"] == [4., 2.] and seal_sha == SEAL_SHA, "registered matrix or seal changed")
    old = predecessor()
    old.input_contract()
    admitted = old.load_input(raw, seal, seal_sha, clock)
    finite = old.strict_json(finite_raw)
    finite_conditions = {(c["scenario_id"], c["grid_limit_kw"]): c for c in finite["conditions"]}
    site_raw = (HERE / "site-inputs.json").read_bytes()
    require(sha(site_raw) == protocol["site_input_sha256"], "registered site input bytes changed")
    site = old.strict_json(site_raw)
    require(site["predecessor_sha256"] == PREDECESSOR_SHA and len(site["conditions"]) == 6,
            "site schedule source or denominator changed")
    site_conditions = {(c["scenario_id"], c["grid_limit_kw"]): c for c in site["conditions"]}
    require(len(site_conditions) == 6 and set(site_conditions) == set(finite_conditions), "site schedule matrix changed")
    rows = []
    for case in admitted["cases"]:
        for grid in protocol["grid_limits_kw"]:
            row = {"scenario_id": case["scenario_id"], "grid_limit_kw": grid,
                   "prior_lattice_feasible": finite_conditions[case["scenario_id"], grid]["shared_feasibility"]}
            rows.append(row)
            try:
                blocks = []
                schedule = site_conditions[case["scenario_id"], grid]["base_frames"]
                require(len(schedule) == 192, "complete frozen site schedule required")
                for index, hour in enumerate(case["hours"]):
                    base = tuple(old.Frame(**f) for f in schedule[index * 4:index * 4 + 4])
                    require(all(f.grid == grid and f.buy == hour["price_eur_kwh"] for f in base),
                            "frozen site schedule grid or tariff differs")
                    blocks.append([(edge, tuple(replace(f, load=f.load + edge["electrical_kw"]) for f in base))
                                   for edge in hour["edges"] if edge["valid"]])
                result = solve(blocks)
                row.update(status=result["status"], processed_backward_hours=result["processed_backward_hours"],
                           reachability_layers=[{str(s): intervals_record(layer[s]) for s in range(7)} for layer in result["layers"]],
                           witness=None)
                if "failure" in result:
                    row["failure"] = result["failure"]
                if result["witness"] is not None:
                    witness = result["witness"]
                    row["witness"] = {"thermal_states": witness["thermal_states"], "edge_ids": witness["edge_ids"],
                        "battery_energy_kwh": [encode(e) for e in witness["battery_energy_kwh"]],
                        "quarters": [{**q, "action": {k: encode(v) for k, v in q["action"].items()}} for q in witness["quarters"]]}
                    row["non_lattice_boundary_states"] = sum((e * 4).denominator != 1 for e in witness["battery_energy_kwh"])
                if row["status"] == "continuous_battery_feasible":
                    thermal = old.replay_thermal_path(case, result["witness"])
                    row["thermal_replay"] = thermal
                    require(thermal["valid"], "raw thermal/zone replay failed")
                    require(len(result["witness"]["quarters"]) == 192, "incomplete witness")
                    row["interpretation"] = ("A retained exact rational witness resolves this battery-lattice restriction within the same finite thermal model."
                                             if not row["prior_lattice_feasible"] else "Positive feasibility control; no optimized energy comparison.")
                elif row["status"] == "continuous_battery_infeasible":
                    row["interpretation"] = "No path in the exact continuous-battery/finite-thermal time-discrete model; continuous thermal/physical feasibility remains unresolved."
            except Exception as exc:
                row.update(status="condition_error", failure={"type": type(exc).__name__, "reason": str(exc)})
    value = {"schema": VERSION, "protocol_sha256": sha(canonical(protocol)), "source_sha256": IMPLEMENTATION_SHA,
             "predecessor_sha256": PREDECESSOR_SHA, "admission_id": admitted["admission_id"],
             "prior_study_run_id": finite["run_id"],
             "site_input_file_sha256": sha(site_raw),
             "admission_file_sha256": ADMISSION_SHA, "prior_study_file_sha256": FINITE_STUDY_SHA,
             "logical_selection_time": clock, "scheduled_conditions": 6, "processed_conditions": len(rows), "rows": rows,
             "feasible_conditions": sum(r["status"] == "continuous_battery_feasible" for r in rows),
             "infeasible_conditions": sum(r["status"] == "continuous_battery_infeasible" for r in rows),
             "error_conditions": sum(r["status"] not in ("continuous_battery_feasible", "continuous_battery_infeasible") for r in rows),
             "evidence_class": "simulated", "new_measurements": 0, "new_independent_confirmatory_units": 0,
             "empirical_validation": False, "control_authority": "none",
             "interpretation": "Exact reachability of continuous battery inventory on an unchanged finite hourly thermal graph and quarter-hour site bus; no energy optimization, native Simulator execution, continuous thermal optimum or real-device claim."}
    value["run_id"] = sha(canonical(value))
    return value
