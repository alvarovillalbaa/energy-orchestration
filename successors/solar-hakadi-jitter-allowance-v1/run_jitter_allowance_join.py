"""Transfer minimum modeled allowances for the fixed TalTech dispatch."""

import argparse
from fractions import Fraction as Q
from itertools import product
from math import ceil
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
ROOT = OWNER.parent
HELPER = HERE.with_name("solar-hakadi-offset-voltage-v1") / "run_join.py"
DISPATCH = OWNER / "docs/results/2026/12-03/solar-hakadi-charge-2c-origin-offset-sizing.json"
STORAGE = ROOT / "storage-density"
PRODUCER = STORAGE / "successors/hakadi-charge-2c-jitter-allowance-v1"
RECEIPT = STORAGE / "docs/results/2026/12-03/hakadi-charge-2c-jitter-allowance-verification.json"
FREEZE = HERE / "freeze.json"
STUDY = HERE / "results/study.json"
ROLES = ("dispatch", "dispatch_with_reserve")

sys.path.insert(0, str(HELPER.parent))
from run_join import claim, digest, encode, load, need


def bind():
    plan = load(HERE / "protocol.json")
    proof = load(RECEIPT)
    method, result = PRODUCER / "freeze.json", PRODUCER / "results/study.json"
    bound = {DISPATCH: plan["dispatch_sha256"], RECEIPT: plan["storage_verification_sha256"],
             method: proof["freeze_sha256"], result: proof["study_sha256"], HELPER: plan["helper_sha256"]}
    for path, want in bound.items():
        need(path.resolve() == path and path.is_relative_to(ROOT) and digest(path) == want, "confined pinned artifacts")
    audit = proof["independent_audit"]
    need(proof["status"] == audit["status"] == "PASS" and proof["gitless"] and proof["exact_replay"]
         and audit["study_sha256"] == bound[result] and load(method)["study"] == plan["storage_study"],
         "verified producer result")
    dispatch, source = load(DISPATCH), load(result)
    keys = ("count", "voltage_tick_V", "charge_window_ms", "quarter_ms", "current_bias_bound_A", "voltage_bias_bound_V",
            "tolerance_A", "reserve_W", "preceding_discharge_label_C")
    need(source["study"] == plan["storage_study"] and source["freeze_sha256"] == bound[method]
         and dispatch["status"] == "PASS" and dispatch["kind"] == "post_2c_archive_minimum_opening_charge_offset"
         and dispatch["cells_per_series_string"] == 2 and all(Q(source[k]) == Q(dispatch[k]) for k in keys),
         "same dispatch topology and uncertainty allowances")
    base = Q(dispatch["charge_AC_W"])*Q(dispatch["charge_efficiency"])
    need(base == Q(source["base_pack_terminal_requirement_W"]) == Q(dispatch["pack_terminal_requirement_W"])
         and base+Q(dispatch["reserve_W"]) == Q(dispatch["reserve_target_pack_W"]), "same terminal power targets")
    roles = {(r["cap_ticks"], r["radius_ticks"], r["power_role"]) for r in source["cases"]}
    need(roles == {(*point, role) for point, role in product(plan["cap_and_radius_ticks"], ROLES)}
         and len(roles) == len(source["cases"]) == audit["cases"] and audit["post_2c_samples"] == source["post_2c_samples"]
         and audit["closed_grid_minima"] == sum(r["grid_minimum_closed"] for r in source["cases"]), "complete producer cases")
    names = ("README.md", "protocol.json", "run_jitter_allowance_join.py")
    freeze = {"study": plan["study"], "binding_sha256": {str(p.relative_to(ROOT)): h for p, h in bound.items()},
              "files_sha256": {n: digest(HERE/n) for n in names}}
    return dispatch, source, freeze


def pair_cases(source):
    groups = {}
    for row in source["cases"]:
        groups.setdefault((row["cap_ticks"], row["radius_ticks"]), {})[row["power_role"]] = row
    return sorted(groups.items())


def build(dispatch, source, marker):
    cases = []
    a = Q(source["allowance_tick_mAh"])
    for (cap, r), roles in pair_cases(source):
        base, reserve = (roles[k] for k in ROLES)
        lo, hi = base["last_excluded_allowance_ticks"], reserve["first_attained_allowance_ticks"]
        need(lo < hi, "increasing terminal requirement preserves feasibility order")
        power = source["count"]*Q(reserve["witness"]["pair_minimum_mean_power_W"][0])
        cases.append({"cap_ticks": cap, "cap_V": cap*Q(source["voltage_tick_V"]), "radius_ticks": r,
                      "radius_ms": r*Q(source["radius_tick_ms"]), "last_excluded_allowance_mAh": lo*a,
                      "first_attained_allowance_mAh": hi*a, "exact_grid_minimum_throughout": lo+1 == hi,
                      "witness_terminal_power_lower_W": power})
    fields = ("count", "charge_AC_W", "dispatch_stock_AC_requirement_Wh", "reserve_W")
    return marker | {k: dispatch[k] for k in fields} | {"allowance_tick_mAh": source["allowance_tick_mAh"],
              "terminal_target_W_interval": [dispatch["pack_terminal_requirement_W"], dispatch["reserve_target_pack_W"]],
              "cases": cases}


def audit(dispatch, source, saved):
    targets = dict(zip(ROLES, (Q(dispatch[k]) for k in ("pack_terminal_requirement_W", "reserve_target_pack_W")), strict=True))
    a, step = Q(source["allowance_tick_mAh"]), Q(source["radius_tick_ms"])
    for row in source["cases"]:
        w = row["witness"]
        windows = w["windows"]
        radius = row["radius_ticks"]*step
        need(Q(row["radius_ms"]) == radius and [p["cell"] for p in windows] == [1, 2], "paired windows and radius")
        for p in windows:
            t = Q(p["nominal_start_ms"])
            need(list(map(Q, p["actual_start_interval_ms"])) == [t-radius, t+radius]
                 and Q(p["worst_peak_voltage_ticks"]) <= row["cap_ticks"], "complete timing and voltage interval")
        x, y = [list(map(Q, p["charge_extremes_Ah"])) for p in windows]
        lo, hi = y[0]-x[1], y[1]-x[0]
        d = Q(w["signed_opening_offset_Ah"])
        need([lo, hi] == list(map(Q, w["correction_interval_Ah"])) and lo <= d <= hi
             and d == min(max(Q(0), lo), hi), "exact fixed minimum correction for the witness")
        gap = max(max(Q(x[1])-Q(y[0]), Q(y[1])-Q(x[0])) for x,y in
                  zip(*(p["downshifted_quarter_mean_intervals_A"] for p in windows), strict=True))
        need(gap == Q(w["nominal_worst_quarter_gap_A"])
             and gap+2*Q(dispatch["current_bias_bound_A"]) <= Q(dispatch["tolerance_A"]), "quarter current clearance")
        power = [sum(Q(p["minimum_mean_power_W"][i]) for p in windows) for i in (0, 1)]
        need(power == list(map(Q, w["pair_minimum_mean_power_W"])) and power[0]*source["count"] >= targets[row["power_role"]]
             and Q(row["required_terminal_W"]) == targets[row["power_role"]], "worst mean power and target")
        first, last = row["first_attained_allowance_ticks"], row["last_excluded_allowance_ticks"]
        need(first == ceil(1000*abs(d)/a) and last < first
             and row["grid_minimum_closed"] == (last+1 == first) == (row["remaining_competitive_boxes"] == 0), "grid allowance witness")
    for row, ((cap, r), roles) in zip(saved["cases"], pair_cases(source), strict=True):
        low, high = (roles[k] for k in ROLES)
        ex, hit = low["last_excluded_allowance_ticks"], high["first_attained_allowance_ticks"]
        need(row["cap_ticks"] == cap and row["radius_ticks"] == r and Q(row["radius_ms"]) == r*step
             and Q(row["cap_V"]) == cap*Q(source["voltage_tick_V"])
             and Q(row["last_excluded_allowance_mAh"]) == ex*a and Q(row["first_attained_allowance_mAh"]) == hit*a
             and row["exact_grid_minimum_throughout"] == (ex+1 == hit), "full power interval allowance bracket")
        power = sum(Q(x["minimum_mean_power_W"][0]) for x in high["witness"]["windows"])*source["count"]
        need(Q(row["witness_terminal_power_lower_W"]) == power, "reserve witness power")
    need(saved["dispatch_stock_AC_requirement_Wh"] == dispatch["dispatch_stock_AC_requirement_Wh"]
         and list(map(Q, saved["terminal_target_W_interval"])) == list(targets.values()), "pinned dispatch stock and power")
    return {"status": "PASS", "producer_json_only": True, "witnesses": len(source["cases"]),
            "power_intervals": len(saved["cases"]), "closed_power_intervals": sum(r["exact_grid_minimum_throughout"] for r in saved["cases"])}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "capture", "replay", "audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    dispatch, source, method = bind()
    if args.action == "seal":
        need(not STUDY.parent.exists(), "fresh dispatch opening allowance comparison")
        claim(FREEZE, method)
        print(digest(FREEZE))
        return
    need(load(FREEZE) == method and digest(FREEZE) == args.freeze_sha256, "pinned dispatch allowance method")
    marker = {"study": method["study"], "freeze_sha256": args.freeze_sha256}
    first = STUDY.with_name("first-attempt.json")
    if args.action == "capture":
        STUDY.parent.mkdir()
        claim(first, marker)
        claim(STUDY, build(dispatch, source, marker))
        print(digest(STUDY))
        return
    need(load(first) == marker and digest(STUDY) == args.study_sha256, "pinned dispatch allowance result")
    if args.action == "replay":
        need(encode(build(dispatch, source, marker)) == STUDY.read_bytes(), "byte-identical allowance replay")
        print(args.study_sha256)
    else:
        sys.stdout.buffer.write(encode(audit(dispatch, source, load(STUDY)) | {"study_sha256": args.study_sha256}))


if __name__ == "__main__":
    main()
