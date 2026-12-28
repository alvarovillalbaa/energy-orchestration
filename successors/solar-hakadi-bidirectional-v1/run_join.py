"""Join charge-window, discharge and dispatch certificates in exact AC units."""

import argparse
from fractions import Fraction as Q
from itertools import product
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
ROOT = OWNER.parent
RESULTS = HERE / "results"
FREEZE = HERE / "freeze.json"
PLAN = HERE / "protocol.json"
SERIES_UNITS = {
    "cutoff": "uV", "power": "terminal_nW_per_series_pair",
    "work": "terminal_nWh_per_series_pair",
}

sys.path.insert(0, str(OWNER / "tools"))
from verify_no_preview_export import digest, need, read


def encoded(value):
    return (json.dumps(value, default=str, indent=2, sort_keys=True) + "\n").encode()


def claim(path, value):
    with path.open("xb") as stream:
        stream.write(encoded(value))


def bind():
    plan = read(PLAN)
    pins = {}

    def artifact(name, pin):
        path = ROOT / name
        need(path.resolve() == path and path.suffix == ".json" and digest(path) == pin, "pinned " + name)
        pins[name] = pin
        return read(path)

    def receipt(role, owner, study, day="03"):
        return artifact(f"{owner}/docs/results/2026/12-{day}/{study}-verification.json",
                        plan[f"{role}_receipt_sha256"])

    def producer(role, owner, study):
        proof = receipt(role, owner, study)
        result = artifact(f"{owner}/successors/{study}-v1/results/study.json", proof["study_sha256"])
        audit = proof["independent_audit"]
        need(proof["status"] == audit["status"] == "PASS" and
             audit["study_sha256"] == proof["study_sha256"] and
             result["freeze_sha256"] == proof["freeze_sha256"], "verified " + study)
        return result, audit

    threshold, threshold_audit = producer("threshold", "solar-capture", "pv-hakadi-charge-threshold")
    dispatch, dispatch_audit = producer("replacements", "solar-capture", "pv-hakadi-minimum-replacements")
    dispatch_meta = artifact("solar-capture/successors/pv-hakadi-minimum-replacements-v1/freeze.json",
                             dispatch["freeze_sha256"])
    charge_w = Q(threshold["witness"]["charge_AC_mW"]) / 1000
    eta_c = Q(plan["charge_efficiency"])
    need(threshold_audit["exact_charge_threshold"] and dispatch_audit["attains_target_with_minimum_replacements"]
         and charge_w == Q(dispatch["charge_AC_mW"]) / 1000 and dispatch["fixed_runs"] == 94
         and len(dispatch["compulsory_replacements"]) == dispatch_audit["compulsory_replacements"] == 6
         and dispatch["common_capacity_Wh"] == dispatch["target_capacity_Wh"]
         and charge_w * eta_c == threshold["strings"] * Q(threshold["per_string_required_terminal_W"]),
         "same exact charger, units and 100-run stock witness")

    stock, stock_audit = producer("grid", "storage-density", "hakadi-grid-stock")
    request_path = "energy-orchestration/successors/solar-hakadi-fixed-cutoff-v1/request.json"
    request = artifact(request_path, stock["request_sha256"])
    continuous = receipt("continuous", "energy-orchestration", "solar-hakadi-continuous-cutoff", "02")
    base_path = "energy-orchestration/successors/solar-hakadi-continuous-cutoff-v1/request.json"
    base = artifact(base_path, continuous["request_sha256"])
    discharge_w, eta_d = Q(base["AC_discharge_W"]), Q(base["discharge_efficiency"])
    one_c = continuous["rates"]["1"]
    prior = receipt("grid_join", "energy-orchestration", "solar-hakadi-grid-stock")
    prior_path = "energy-orchestration/successors/solar-hakadi-grid-stock-v1/results/study.json"
    prior_result = artifact(prior_path, prior["study_sha256"])
    need(prior["status"] == "PASS" and Q(prior_result["AC_discharge_W"]) == discharge_w
         and dispatch_meta["source_sha256"][prior_path] == pins[prior_path]
         and prior["files_sha256"][base_path] == pins[base_path]
         and prior["files_sha256"][request_path] == pins[request_path], "same dispatch power and stock accounting")
    need(continuous["status"] == "PASS" and Q(continuous["AC_discharge_W"]) == discharge_w
         and pins[base_path] == request["base_request_sha256"]
         and one_c["excluded_smaller_count"]["reason"] == "power"
         and Q(one_c["excluded_smaller_count"]["maximum_AC_W"]) < discharge_w
         and stock["units"] == SERIES_UNITS and stock_audit["grid_rows_checked"] == 60
         and stock["persistence_interval_equivalent_ms"] == request["persistence_interval_equivalent_ms"] == [0, 2000]
         and one_c["minimum_strings"] == min(request["counts_by_rate_C"]["1"])
         and 0 in request["extra_common_offset_halfwidths_uV"], "same discharge boundary and zero-timer power exclusion")

    frontier, frontier_audit = producer("frontier", "storage-density", "hakadi-charge-count-frontier")
    halves, _ = producer("half_window", "storage-density", "hakadi-charge-half-window")
    ceiling, _ = producer("voltage_ceiling", "storage-density", "hakadi-charge-voltage-ceiling")
    demand = charge_w * eta_c
    need(Q(frontier["pack_terminal_requirement_W"]) == demand
         and frontier_audit["exact_matches_checked"] == len(frontier["cases"]) == 3
         and frontier["voltage_tick_V"] == halves["voltage_tick_V"] == ceiling["voltage_tick_V"] == "1/10000"
         and frontier["charge_window_ms"] == halves["charge_window_ms"] == ceiling["charge_window_ms"] == 10000
         and halves["half_ms"] == 5000 and 80 * Q(halves["required_terminal_W_per_string"]) == demand,
         "same charge-window units and pack demand")
    charges = {}
    for row in frontier["cases"]:
        cap, count = row["cap_ticks"], row["count"]
        power, obstruction = Q(row["witness_terminal_lower_W"]), Q(row["smaller_count_obstruction"])
        need(row["exact_half_match"] and count * Q(row["required_terminal_W"]) == demand <= count * power
             and row["smaller_count"] == count - 1, "same-cap attaining charge window")
        if row["smaller_count_exclusion"] == "full_window_upper":
            need((count - 1) * obstruction < demand, "adjacent charge count excluded by power")
        else:
            preceding = halves["cases"][str(cap)]
            need(count == 81 and row["smaller_count_exclusion"] == "half_window_difference"
                 and obstruction == Q(preceding["minimum_half_current_difference_A"][0]) > 0,
                 "adjacent charge count excluded by current mismatch")
        charges[cap] = (count, power)
    full_cap = 41000
    half_row = halves["cases"][str(full_cap)]
    pair_ceiling = Q(ceiling["curves"][str(full_cap)]["pair_power_enclosure_W"][1])
    power = sum(Q(row["lower_power_W"]) for row in half_row["witness"]["windows"])
    need(79 * pair_ceiling < demand <= 80 * power
         and half_row["witness"]["mode"] == "continuity"
         and all(Q(value) == 0 for value in half_row["minimum_half_current_difference_A"]),
         "4.10 V charge minimum")
    charges[full_cap] = (80, power)
    need(sorted(charges) == plan["charge_caps_ticks"], "all registered charge caps")

    grid = {}
    for row in stock["rows"]:
        key = tuple(row[name] for name in ("rate_C", "grid_mV", "extra_halfwidth_uV"))
        count = row["strings"]
        power_lo, power_hi = row["terminal_power_nW"]
        work_lo, work_hi = row["terminal_work_nWh"]
        need(0 < power_lo <= power_hi and 0 < work_lo <= work_hi
             and row["programmed_cutoff_uV"] % (key[1] * 1000) == 0
             and power_lo * eta_d * count >= discharge_w * 10**9, "producer cutoff clears AC discharge power")
        grid.setdefault(key, {})[count] = row
    keys = set(product(request["counts_by_rate_C"], request["programmed_cutoff_grids_mV"],
                       request["extra_common_offset_halfwidths_uV"]))
    need(grid.keys() == keys and len(stock["rows"]) == 60
         and all(sorted(rows) == request["counts_by_rate_C"][key[0]] for key, rows in grid.items()),
         "complete discharge grid")
    context = (charge_w, discharge_w, Q(dispatch["common_capacity_Wh"]), eta_c, eta_d, one_c["minimum_strings"])
    method = {"study": plan["study"], "binding_sha256": pins,
              "files_sha256": {name: digest(HERE / name) for name in ("README.md", "protocol.json", "run_join.py")},
              "owner_tools_sha256": {"tools/verify_no_preview_export.py": digest(OWNER / "tools/verify_no_preview_export.py")}}
    return method, context, charges, grid


def build(context, charges, grid):
    charge_w, discharge_w, stock_wh, eta_c, eta_d, one_c_min = context
    rows = []
    for cap, (charge_count, charge_pair_w) in sorted(charges.items()):
        for (rate, step, radius), profiles in sorted(grid.items()):
            lower = max(charge_count, one_c_min) if rate == "1" else charge_count
            count = lower
            if rate == "1":
                need(lower == min(profiles), "1C adjacent count has a maximum stock bound")
                lo, hi = profiles[lower]["terminal_work_nWh"]
                stock_scale = eta_d * lower / 10**9
                need(not lo * stock_scale < stock_wh <= hi * stock_scale, "ambiguous adjacent work bound")
                if hi * stock_scale < stock_wh:
                    count += 1
            viable = [p for n, p in profiles.items() if n <= count]
            profile = max(viable, key=lambda p: p["terminal_work_nWh"][0])
            scale = eta_d * count / 10**9
            power = scale * profile["terminal_power_nW"][0]
            work = scale * profile["terminal_work_nWh"][0]
            charge_cap = count * charge_pair_w / eta_c
            need(power >= discharge_w and work >= stock_wh and charge_cap >= charge_w, "all three resource floors")
            rows.append({"charge_cap_ticks": cap, "charge_minimum_strings": charge_count, "rate_C": rate,
                         "grid_mV": step, "extra_halfwidth_uV": radius, "fixed_stock_minimum_strings": count,
                         "dispatch_minimum_strings_interval": [lower, count],
                         "discharge_profile_source_count": profile["strings"],
                         "programmed_cutoff_uV": profile["programmed_cutoff_uV"],
                         "archive_charge_window_AC_equivalent_W": str(charge_cap),
                         "discharge_AC_lower_W": str(power), "deliverable_stock_lower_Wh": str(work)})
    return {"charge_AC_W": str(charge_w), "discharge_AC_W": str(discharge_w),
            "fixed_stock_AC_Wh": str(stock_wh), "charge_window_ms": 10000,
            "voltage_tick_V": "1/10000", "runs": 100, "rows": rows}


def audit(result, context, charges, grid):
    charge_w, discharge_w, stock_wh, eta_c, eta_d, one_c_min = context
    coverage = set()
    for row in result["rows"]:
        cap, rate, step, radius = (row[name] for name in ("charge_cap_ticks", "rate_C", "grid_mV", "extra_halfwidth_uV"))
        coverage.add((cap, rate, step, radius))
        charge_min, pair_w = charges[cap]
        profiles = grid[rate, step, radius]
        count = row["fixed_stock_minimum_strings"]
        viable = []
        for n in range(1, count + 1):
            if n < charge_min or (rate == "1" and n < one_c_min) or pair_w < charge_w * eta_c / n:
                continue
            candidates = [profile for m, profile in profiles.items() if m <= n
                          and profile["terminal_power_nW"][0] >= discharge_w / eta_d / n * 10**9
                          and profile["terminal_work_nWh"][0] >= stock_wh / eta_d / n * 10**9]
            if candidates:
                viable.append(n)
        profile = profiles[row["discharge_profile_source_count"]]
        if rate == "1" and count > one_c_min:
            maximum_work = profiles[one_c_min]["terminal_work_nWh"][1]
            need(maximum_work < stock_wh * 10**9 / eta_d / one_c_min, "adjacent 1C count excluded at fixed stock")
        need(viable == [count] and row["programmed_cutoff_uV"] == profile["programmed_cutoff_uV"]
             and profile["strings"] <= count and pair_w == Q(row["archive_charge_window_AC_equivalent_W"]) * eta_c / count
             and profile["terminal_work_nWh"][0] == Q(row["deliverable_stock_lower_Wh"]) / eta_d / count * 10**9
             and profile["terminal_power_nW"][0] == Q(row["discharge_AC_lower_W"]) / eta_d / count * 10**9
             and row["dispatch_minimum_strings_interval"] == [max(charge_min, one_c_min if rate == "1" else 0), count],
             "independent terminal-coordinate count and resource check")
    need(len(coverage) == len(result["rows"]) == len(charges) * len(grid) == 120, "complete unique join rows")
    return len(coverage)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("seal", "capture", "replay", "audit"))
    parser.add_argument("--freeze-sha256")
    parser.add_argument("--study-sha256")
    args = parser.parse_args()
    method, *inputs = bind()
    if args.action == "seal":
        need(not RESULTS.exists(), "fresh bidirectional sizing join")
        claim(FREEZE, method)
        print(digest(FREEZE))
        return
    need(digest(FREEZE) == args.freeze_sha256 and read(FREEZE) == method, "pinned bidirectional join method")
    marker = {"study": method["study"], "freeze_sha256": args.freeze_sha256}
    first, result = RESULTS / "first-attempt.json", RESULTS / "study.json"
    if args.action == "capture":
        RESULTS.mkdir()
        claim(first, marker)
        claim(result, marker | build(*inputs))
        print(digest(result))
        return
    need(read(first) == marker and digest(result) == args.study_sha256, "pinned bidirectional join result")
    if args.action == "audit":
        output = {"status": "PASS", "study_sha256": args.study_sha256, "rows_checked": audit(read(result), *inputs)}
        print(encoded(output).decode(), end="")
    else:
        need(encoded(marker | build(*inputs)) == result.read_bytes(), "byte-identical artifact-only bidirectional join")
        print(args.study_sha256)


if __name__ == "__main__":
    main()
