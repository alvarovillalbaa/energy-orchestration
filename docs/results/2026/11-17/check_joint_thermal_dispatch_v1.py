"""Independent short-window optimization arithmetic, not a main study.

No full48h forcing matrix is executed. The reviewed optimizer source pin is
mandatory. Native code supplies only the API under test and its Frame type;
the reference route enumeration derives battery and bus equations separately.
"""

import argparse
from dataclasses import replace
from fractions import Fraction as F
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import sys

OWNER = Path(__file__).resolve().parents[4]
TARGET = OWNER/"successors/joint-thermal-dispatch-v1/optimizer.py"


def require(condition, reason):
    if not condition:
        raise AssertionError(reason)


def independent_move(frame, before, after):
    """Stored-binary64 graph weight from independent battery/bus equations.

    The arithmetic order matches the declared native bus equation so exact
    dyadic edge costs can be compared; no optimizer/native physics helper runs.
    All fixture feasibility margins are well outside the1e-9 support tolerance.
    """
    delta = (after-before)*.25
    charge = max(0., delta/(.25*.9))
    discharge = max(0., -delta*.9/.25)
    if max(charge, discharge) > 3.+1e-9:
        return None
    net = frame.load+charge-frame.pv-frame.wind-discharge
    imported = min(max(net, 0.), frame.grid)
    exported = min(max(-net, 0.), frame.grid)
    curtailed = max(-net-exported, 0.)
    if net-imported > 1e-9 or curtailed > frame.pv+frame.wind+1e-9:
        return None
    return F.from_float(float(imported))/4


def exhaustive_routes(frames, initial, terminal=None):
    """Direct depth-first enumeration, not Bellman/kernel optimization."""
    tables = [{(a, b): independent_move(frame, a, b) for a in range(9) for b in range(9)}
              for frame in frames]
    found = []

    def visit(index, state, cost, path):
        if index == len(frames):
            if terminal is None or state == terminal:
                found.append((cost, path))
            return
        targets = (terminal,) if terminal is not None and index == len(frames)-1 else range(9)
        for target in targets:
            value = tables[index][state, target]
            if value is not None:
                visit(index+1, target, cost+value, path+(target,))

    visit(0, initial, F(0), (initial,))
    return found


def manufactured_hours():
    """All49thermal edges/hour, independently derived exact nominal constants.

    Two positive-heat hours avoid auxiliary switching at a zero-production
    equality. H=.2,C=5,Ttarget20,outdoor10/-10,internal1/1 imply Q=1/5kW_th;
    source heating COP at35degC is3.4/2.4. Only the algorithm-level graph is
    tested here, not the separately owned RC/thermal admission implementation.
    """
    hours, nominal = [], {}
    for index, (heat, cop) in enumerate(((F(1), F(17, 5)), (F(5), F(12, 5)))):
        edges = []
        for before in range(7):
            for after in range(7):
                delta = F(after)-F(99, 100)*before
                charge = max(F(0), delta/F(19, 20))
                discharge = max(F(0), -delta*F(19, 20))
                generation = heat+charge-discharge
                valid = max(charge, discharge) <= 6 and 0 <= generation <= 16
                power = generation/cop+(F(11, 50) if generation else F(1, 50)) if valid else None
                edge = {"edge_id": f"authored:{index}:{before}:{after}", "source_state": before,
                        "target_state": after, "valid": valid, "electrical_kw": float(power) if valid else None}
                edges.append(edge)
                nominal[index, before, after] = power
        hours.append({"edges": edges, "required_useful_heat_kw": float(heat), "cop": float(cop)})
    return tuple(hours), nominal


def native_frames(module, power, hour):
    return tuple(module.Frame(1.+power, 0. if hour == 0 else 2., 0., .2, .05, 2.) for _ in range(4))


def nominal_trajectory_cost(powers, path):
    cost, old = F(0), 4
    for index, after in enumerate(path[1:]):
        delta = F(after-old, 4)
        charge = max(F(0), delta/(F(1, 4)*F(9, 10)))
        discharge = max(F(0), -delta*F(9, 10)/F(1, 4))
        net = 1+powers[index//4]+charge-(0 if index < 4 else 2)-discharge
        cost += max(F(0), net)/4
        old = after
    return cost


def check_two_hour(module):
    hours, nominal = manufactured_hours()
    base = tuple(tuple(module.Frame(1., 0. if h == 0 else 2., 0., .2, .05, 2.) for _ in range(4))
                 for h in range(2))
    problem = module.prepare_problem(hours, base)
    references = {}
    for middle in range(7):
        p0, p1 = nominal[0, 0, middle], nominal[1, middle, 0]
        if p0 is None or p1 is None:
            continue
        frames = native_frames(module, float(p0), 0)+native_frames(module, float(p1), 1)
        routes = exhaustive_routes(frames, 4, 4)
        references[middle] = {"routes": routes, "frames": frames, "powers": (p0, p1)}
    require({s: len(r["routes"]) for s, r in references.items()} == {0: 1, 1: 1, 2: 1, 3: 1, 4: 31, 5: 0},
            "independent physical route denominator differs")
    # Same registered macro tie order as the implementation, not an energy-ranked
    # seed: first feasible middle thermal stock, then battery boundary/route.
    seed_stock = min(s for s, r in references.items() if r["routes"])
    seed = min(references[seed_stock]["routes"], key=lambda item: (item[1][4], item[1][:5], item[1][4:]))
    thermal_candidates = []
    for stock, record in references.items():
        fixed = next((r for r in record["routes"] if r[1] == seed[1]), None)
        if fixed is not None:
            thermal_candidates.append((fixed[0], stock, fixed[1]))
    thermal = min(thermal_candidates)
    baseline = min(references[thermal[1]]["routes"])
    joint = min((cost, stock, path[4], path[:5], path[4:], path)
                for stock, record in references.items() for cost, path in record["routes"])
    result = module.compare_algorithms(problem)
    require(result["feasible"], "complete seed/joint fixture became infeasible")
    expected = {"seed": (seed_stock, seed), "thermal_update": (thermal[1], (thermal[0], thermal[2])),
                "coordinate": (thermal[1], baseline), "joint": (joint[1], (joint[0], joint[5]))}
    for name, (stock, (cost, path)) in expected.items():
        actual = result[name]
        require(actual["thermal_states"] == (0, stock, 0) and actual["battery_states"] == path and actual["cost"] == cost,
                name+" differs from exhaustive stored-weight graph reference")
    nominal_baseline = nominal_trajectory_cost(references[1]["powers"], baseline[1])
    nominal_joint = nominal_trajectory_cost(references[4]["powers"], joint[5])
    require(nominal_baseline == F(4240613, 1550400) and nominal_joint == F(3138923, 1162800),
            "independent rational physical cost oracle differs")
    require(nominal_baseline-nominal_joint == F(166147, 4651200), "strict-gap rational oracle differs")
    require(math.isclose(float(baseline[0]), float(nominal_baseline), rel_tol=2e-12) and
            math.isclose(float(joint[0]), float(nominal_joint), rel_tol=2e-12), "binary64/nominal arithmetic support differs")
    return {"status": "PASS", "candidate_middle_stocks": 7, "thermal_admissible_middle_stocks": 6,
            "full_feasible_battery_paths": sum(len(r["routes"]) for r in references.values()),
            "seed_mid_thermal_kwh_th": seed_stock, "coordinate_mid_thermal_kwh_th": thermal[1],
            "joint_mid_thermal_kwh_th": joint[1], "coordinate_nominal_import_kwh": str(nominal_baseline),
            "joint_nominal_import_kwh": str(nominal_joint), "nominal_strict_gap_kwh": str(nominal_baseline-nominal_joint),
            "exact_stored_weight_cost_match": True}


def check_all_kernel_pairs(module):
    frames = native_frames(module, float(F(883, 1200)), 1)
    kernel = module.battery_kernel(frames)
    counts, separated = 0, False
    for initial in range(9):
        all_routes = exhaustive_routes(frames, initial)
        for terminal in range(9):
            routes = [r for r in all_routes if r[1][-1] == terminal]
            key = initial, terminal
            require((key in kernel.best) == bool(routes) == (key in kernel.feasible), "kernel coverage differs")
            if not routes:
                continue
            best = min(routes)
            lexical = min(routes, key=lambda item: item[1])
            require((kernel.best[key].cost, kernel.best[key].states) == best, "minimum-energy route differs")
            require((kernel.feasible[key].cost, kernel.feasible[key].states) == lexical, "lex-feasible route differs")
            separated |= lexical[0] > best[0]
            counts += len(routes)
    require(separated, "fixture did not distinguish seed/energy routes")
    varied = module.battery_kernel(tuple(replace(f, buy=-.08, sell=-.1) for f in frames))
    require(kernel.best == varied.best and kernel.feasible == varied.feasible,
            "tariffs affected the import-energy objective or feasibility seed")
    return {"status": "PASS", "boundary_pairs": 81, "exhaustively_enumerated_routes": counts,
            "lex_feasible_distinct_from_energy_optimal": True, "tariff_invariant": True}


def zero_hour(module, index):
    return {"edges": [{"edge_id": "authored-zero:"+str(index), "source_state": 0, "target_state": 0,
                       "valid": True, "electrical_kw": 0.}], "required_useful_heat_kw": 0., "cop": 1.}


def check_midnight(module):
    hours = tuple(zero_hour(module, i) for i in range(25))
    frames = []
    for hour in range(25):
        frames.append(tuple(module.Frame(.9 if hour == 24 else 0., (1/.9) if hour == 23 else 0.,
                                         0., .2, .05, 0.) for _ in range(4)))
    result = module.compare_algorithms(module.prepare_problem(hours, tuple(frames)))
    expected = (4,)*93+(5, 6, 7, 8, 7, 6, 5, 4)
    for name in ("seed", "thermal_update", "coordinate", "joint"):
        path = result[name]
        require(path["battery_states"] == expected and len(expected) == 101 and expected[96] == 8,
                "midnight inventory was reset or terminal inventory relaxed")
        require(path["cost"] == 0 and path["thermal_states"] == (0,)*26, "midnight zero-import witness differs")
    return {"status": "PASS", "hours": 25, "quarter_intervals": 100, "battery_index_at24h": 8,
            "terminal_battery_index": 4, "exact_import_kwh": "0"}


def check_bounds_and_lattice(module):
    # A complete interior1h window may optimistically draw full inventories.
    hours = tuple({"required_useful_heat_kw": 10. if i == 1 else 0., "cop": 2.} for i in range(3))
    frames = tuple(tuple(module.Frame(2. if i == 1 else 0., 0., 0., .2, .05, 2. if i == 1 else 0.)
                         for _ in range(4)) for i in range(3))
    bounds = {(r["start_hour"], r["end_hour"]): r for r in module.window_bounds(hours, frames)}
    interior, whole = bounds[1, 2], bounds[0, 3]
    for key, expected in (("electrical_lower_kwh", 4.15), ("electrical_upper_kwh", 3.8),
                          ("battery_credit_kwh_e", 1.8), ("thermal_credit_kwh_th", 5.7), ("margin_kwh_e", .35)):
        require(math.isclose(interior[key], expected, abs_tol=2e-12), "interior energy/unit/credit oracle differs")
    require(interior["violated_beyond_arithmetic_support"] and whole["violated_beyond_arithmetic_support"],
            "necessary energy contradiction not reported")
    require(whole["battery_credit_kwh_e"] == whole["thermal_credit_kwh_th"] == 0 and
            math.isclose(whole["margin_kwh_e"], 5., abs_tol=2e-12), "matched whole-horizon stocks received free credit")
    require(bounds[0, 1]["thermal_credit_kwh_th"] == 0 and
            math.isclose(bounds[1, 3]["battery_credit_kwh_e"], .9, abs_tol=2e-12), "prefix/suffix endpoint credit differs")

    lattice_frames = tuple(module.Frame(load, pv, 0., .2, .05, 0.)
                           for load, pv in ((0., .5), (.3, 0.), (0., 0.), (0., 0.)))
    kernel = module.battery_kernel(lattice_frames)
    require((4, 4) not in kernel.best and not exhaustive_routes(lattice_frames, 4, 4),
            "lattice-only infeasibility counterexample unexpectedly feasible")
    result = module.compare_algorithms(module.prepare_problem((zero_hour(module, 0),), (lattice_frames,)))
    require(result["feasible"] is False and result["seed"] is result["joint"] is None,
            "complete seed/joint infeasibility or missing estimate semantics differ")
    bound = module.window_bounds((zero_hour(module, 0),), (lattice_frames,))[0]
    require(not bound["violated_beyond_arithmetic_support"] and
            math.isclose(bound["electrical_lower_kwh"], .075, abs_tol=1e-12) and
            math.isclose(bound["electrical_upper_kwh"], .125, abs_tol=1e-12), "optimistic passing-bound counterexample differs")
    # A continuous-control witness satisfies the same nominal battery equations,
    # full service, power/capacity bounds and exact initial=terminal1kWh.
    charge, discharge = (F(10, 27), F(0), F(0), F(0)), (F(0), F(3, 10), F(0), F(0))
    stock, losses, curtailed = F(1), F(0), F(0)
    for i, (load, pv) in enumerate(((F(0), F(1, 2)), (F(3, 10), F(0)), (F(0), F(0)), (F(0), F(0)))):
        net = load+charge[i]-pv-discharge[i]
        require(net <= 0 and max(charge[i], discharge[i]) <= 3, "continuous full-service/power witness differs")
        stock += (F(9, 10)*charge[i]-discharge[i]/F(9, 10))/4
        require(0 <= stock <= 2, "continuous stock capacity exceeded")
        losses += ((1-F(9, 10))*charge[i]+(1/F(9, 10)-1)*discharge[i])/4
        curtailed += -net/4
    require(stock == 1 and F(1, 8) == F(3, 40)+losses+curtailed, "continuous terminal/bus energy witness differs")
    return {"status": "PASS", "interior_violation_margin_kwh_e": .35, "whole_horizon_margin_kwh_e": 5.,
            "matched_whole_horizon_inventory_credits": "zero", "passing_bound_lattice_infeasible": True,
            "continuous_exact_nominal_witness_feasible": True, "continuous_terminal_stock_kwh": str(stock)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--expected-optimizer-sha256", required=True)
    args = parser.parse_args()
    raw = TARGET.read_bytes()
    actual = hashlib.sha256(raw).hexdigest()
    require(actual == args.expected_optimizer_sha256, "reviewed optimizer source bytes changed")
    sys.path.insert(0, str(OWNER/"src"))
    spec = importlib.util.spec_from_file_location("_independent_joint_optimizer_review", TARGET)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    exec(compile(raw, str(TARGET), "exec"), module.__dict__)
    native_binding = module.source_binding()
    checks = {"two_hour_exhaustive": check_two_hour(module), "four_quarter_kernel": check_all_kernel_pairs(module),
              "midnight_continuity": check_midnight(module), "necessary_bounds_and_lattice": check_bounds_and_lattice(module)}
    result = {"schema_version": "joint-thermal-dispatch-independent-review/1.0.0", "status": "PASS",
              "optimizer_sha256": actual, "checker_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
              "native_source_binding": native_binding, "checks": checks,
              "evidence_class": "independently_authored_software_arithmetic_fixtures", "new_measurements": 0,
              "main_forcing_matrix_executed": False, "writes": 0, "source_copies": 0,
              "limits": ["Short manufactured graph fixtures do not validate EN04/EN05 graph admission or the full registered study.",
                         "Stored-binary64 edge weights and ideal-rational physical equations are distinguished; no continuous optimum or measured performance claim.",
                         "Shared complete feasibility seed makes arm feasibility identical by construction; weak joint dominance is a finite-graph theorem.",
                         "A passing optimistic energy bound proves neither lattice nor continuous feasibility; graph infeasibility is not physical impossibility."]}
    print(json.dumps(result, sort_keys=True, allow_nan=False))


if __name__ == "__main__":
    main()
