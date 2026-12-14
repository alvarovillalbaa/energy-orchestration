"""Join archive timing bounds to the fixed TalTech dispatch requirement range."""

import argparse
from fractions import Fraction as Q
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
ROOT = OWNER.parent
HELPER = HERE.with_name("solar-hakadi-offset-voltage-v1") / "run_join.py"
DISPATCH = OWNER / "docs/results/2026/12-03/solar-hakadi-charge-2c-origin-offset-sizing.json"
STORAGE = ROOT / "storage-density"
PRODUCER = STORAGE / "successors/hakadi-charge-2c-offset-jitter-v1"
RECEIPT = STORAGE / "docs/results/2026/12-03/hakadi-charge-2c-offset-jitter-verification.json"
FREEZE = HERE / "freeze.json"
STUDY = HERE / "results/study.json"
TIGHT = (148, "dispatch_with_reserve")
LOOSE = (150, "dispatch")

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
    roles = {(r["cap_ticks"], r["allowance_mAh"], r["power_role"]) for r in source["cases"]}
    need(roles == {(cap, *corner) for cap in plan["caps_ticks"] for corner in (TIGHT, LOOSE)}
         and len(roles) == len(source["cases"]) == audit["cases"] and audit["post_2c_samples"] == source["post_2c_samples"]
         and audit["closed_grid_maxima"] == sum(r["grid_maximum_closed"] for r in source["cases"]), "complete producer cases")
    files = ("README.md", "protocol.json", "run_offset_jitter_join.py")
    freeze = {"study": plan["study"], "binding_sha256": {str(p.relative_to(ROOT)): h for p, h in bound.items()},
              "files_sha256": {n: digest(HERE/n) for n in files}}
    return dispatch, source, freeze


def corners(source, cap):
    return {(r["allowance_mAh"], r["power_role"]): r for r in source["cases"] if r["cap_ticks"] == cap}


def witness(row):
    attained = row["attained_radius_ticks"]
    return next(p["witness"] for p in row["probes"] if p["radius_ticks"] == attained and p["status"] == "attained")


def build(dispatch, source, marker):
    tick = Q(source["radius_tick_ms"])
    records = []
    for cap in sorted({r["cap_ticks"] for r in source["cases"]}):
        rows = corners(source, cap)
        tight, loose = rows[TIGHT], rows[LOOSE]
        lo = tight["attained_radius_ticks"]
        excluded = loose["excluded_radius_ticks"]
        need(excluded is None or lo < excluded, "monotone radius bounds are consistent")
        margin = source["count"]*Q(witness(tight)["pair_minimum_mean_power_W"][0])-Q(tight["required_terminal_W"])
        high_witness = witness(loose)
        high_power = source["count"]*Q(high_witness["pair_minimum_mean_power_W"][0])
        begins = max(Q(TIGHT[0]), 1000*abs(Q(high_witness["signed_opening_offset_Ah"])))
        span = None
        if excluded == loose["attained_radius_ticks"]+1 and high_power >= Q(dispatch["reserve_target_pack_W"]):
            span = {"allowance_mAh_interval": [begins, Q(LOOSE[0])], "exact_radius_ms": (excluded-1)*tick,
                    "witness_terminal_power_lower_W": high_power}
        records.append({"cap_ticks": cap, "cap_V": cap*Q(dispatch["voltage_tick_V"]), "attained_throughout_ticks": lo,
                        "first_excluded_throughout_ticks": excluded, "radius_bracket_ms": [lo*tick, None if excluded is None else (excluded-1)*tick],
                        "exact_grid_maximum_throughout": excluded == lo+1, "witness_extra_terminal_margin_W": margin,
                        "exact_upper_radius_subrange": span})
    fields = ("count", "charge_AC_W", "dispatch_stock_AC_requirement_Wh", "reserve_W")
    return marker | {k: dispatch[k] for k in fields} | {"allowance_mAh_interval": [TIGHT[0], LOOSE[0]],
              "terminal_target_W_interval": [dispatch["pack_terminal_requirement_W"], dispatch["reserve_target_pack_W"]],
              "radius_tick_ms": source["radius_tick_ms"], "cases": records}


def audit(dispatch, source, saved):
    limits = {"dispatch": Q(dispatch["pack_terminal_requirement_W"]), "dispatch_with_reserve": Q(dispatch["reserve_target_pack_W"])}
    step = Q(source["radius_tick_ms"])
    witnesses = 0
    for r in source["cases"]:
        target = Q(r["required_terminal_W"])
        need(target == limits[r["power_role"]], "matched case power target")
        confirmed = witness(r)
        left, right = confirmed["windows"]
        radius = step*r["attained_radius_ticks"]
        for w, cell in zip((left, right), (1, 2), strict=True):
            t = Q(w["nominal_start_ms"])
            need(w["cell"] == cell and list(map(Q, w["actual_start_interval_ms"])) == [t-radius, t+radius]
                 and Q(w["worst_peak_voltage_ticks"]) <= r["cap_ticks"], "complete timing and voltage interval")
        u, v = (tuple(map(Q, row["charge_extremes_Ah"])) for row in (left, right))
        a = Q(r["allowance_mAh"], 1000)
        lo, hi = max(-a, v[0]-u[1]), min(a, v[1]-u[0])
        need(list(map(Q, confirmed["correction_interval_Ah"])) == [lo, hi]
             and lo <= Q(confirmed["signed_opening_offset_Ah"]) <= hi, "one admissible timing-robust correction")
        gap = max(max(Q(a[1])-Q(b[0]), Q(b[1])-Q(a[0]))
                  for a, b in zip(left["downshifted_quarter_mean_intervals_A"], right["downshifted_quarter_mean_intervals_A"], strict=True))
        need(gap == Q(confirmed["nominal_worst_quarter_gap_A"])
             and gap+2*Q(dispatch["current_bias_bound_A"]) <= Q(dispatch["tolerance_A"]), "quarter mismatch under independent starts")
        power = [sum(Q(w["minimum_mean_power_W"][k]) for w in (left, right)) for k in (0, 1)]
        need(power == list(map(Q, confirmed["pair_minimum_mean_power_W"])) and source["count"]*power[0] >= target,
             "total worst-case mean power meets target")
        excluded = r["excluded_radius_ticks"]
        need(excluded is None or any(p["radius_ticks"] == excluded and p["status"] == "excluded" and not p["remaining_boxes"]
                                    for p in r["probes"]), "fully covered exclusion")
        witnesses += 1
    for row in saved["cases"]:
        pair = corners(source, row["cap_ticks"])
        tight, loose = pair[TIGHT], pair[LOOSE]
        lo, ex = tight["attained_radius_ticks"], loose["excluded_radius_ticks"]
        need(Q(row["cap_V"]) == row["cap_ticks"]*Q(dispatch["voltage_tick_V"])
             and row["attained_throughout_ticks"] == lo and row["first_excluded_throughout_ticks"] == ex
             and row["radius_bracket_ms"] == [str(lo*step), None if ex is None else str((ex-1)*step)]
             and row["exact_grid_maximum_throughout"] == (ex == lo+1), "monotone full-range transfer")
        tight_power = source["count"]*sum(Q(w["minimum_mean_power_W"][0]) for w in witness(tight)["windows"])
        need(Q(row["witness_extra_terminal_margin_W"]) == tight_power-limits[TIGHT[1]], "tight-corner reserve margin")
        loose_witness = witness(loose)
        power = source["count"]*sum(Q(w["minimum_mean_power_W"][0]) for w in loose_witness["windows"])
        subrange = row["exact_upper_radius_subrange"]
        qualified = ex == loose["attained_radius_ticks"]+1 and power >= limits[TIGHT[1]]
        need(bool(subrange) == qualified, "subrange qualification matches reserve and adjacent exclusion")
        if qualified:
            required = 1000*abs(Q(loose_witness["signed_opening_offset_Ah"]))
            need(list(map(Q, subrange["allowance_mAh_interval"])) == [max(Q(TIGHT[0]), required), Q(LOOSE[0])]
                 and Q(subrange["exact_radius_ms"]) == (ex-1)*step
                 and Q(subrange["witness_terminal_power_lower_W"]) == power, "upper radius attained across the subrange")
    need(len(saved["cases"]) == len({r["cap_ticks"] for r in source["cases"]})
         and saved["dispatch_stock_AC_requirement_Wh"] == dispatch["dispatch_stock_AC_requirement_Wh"], "preserved stock and complete caps")
    return {"status": "PASS", "producer_json_only": True, "endpoint_witnesses": witnesses,
            "continuous_allowance_power_rectangles": len(saved["cases"])}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "capture", "replay", "audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    dispatch, source, method = bind()
    if args.action == "seal":
        need(not STUDY.parent.exists(), "fresh dispatch timing comparison")
        claim(FREEZE, method)
        print(digest(FREEZE))
        return
    need(load(FREEZE) == method and digest(FREEZE) == args.freeze_sha256, "pinned dispatch timing method")
    marker = {"study": method["study"], "freeze_sha256": args.freeze_sha256}
    first = STUDY.with_name("first-attempt.json")
    if args.action == "capture":
        STUDY.parent.mkdir()
        claim(first, marker)
        claim(STUDY, build(dispatch, source, marker))
        print(digest(STUDY))
        return
    need(load(first) == marker and digest(STUDY) == args.study_sha256, "pinned dispatch timing result")
    if args.action == "replay":
        need(encode(build(dispatch, source, marker)) == STUDY.read_bytes(), "byte-identical dispatch timing replay")
        print(args.study_sha256)
    else:
        sys.stdout.buffer.write(encode(audit(dispatch, source, load(STUDY)) | {"study_sha256": args.study_sha256}))


if __name__ == "__main__":
    main()
