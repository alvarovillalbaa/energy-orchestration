"""Transfer the fine timing bracket to the fixed TalTech recharge range."""

import argparse
from fractions import Fraction as Q
from math import ceil
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
ROOT = OWNER.parent
HELPER = HERE.with_name("solar-hakadi-offset-voltage-v1") / "run_join.py"
DISPATCH = OWNER / "docs/results/2026/12-03/solar-hakadi-charge-2c-origin-offset-sizing.json"
STORAGE = ROOT / "storage-density"
PRODUCER = STORAGE / "successors/hakadi-charge-2c-jitter-transition-v1"
RECEIPT = STORAGE / "docs/results/2026/12-03/hakadi-charge-2c-jitter-transition-verification.json"
FREEZE = HERE / "freeze.json"
STUDY = HERE / "results/study.json"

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
    need(source["allowance_corners_mAh"] == plan["allowance_corners_mAh"] and source["cap_ticks"] == plan["cap_ticks"]
         and all(audit[k] == source[k] for k in ("post_2c_samples", "grid_maximum_closed_throughout", "tight_corner", "loose_corner")),
         "same scope and audited timing brackets")
    names = ("README.md", "protocol.json", "run_jitter_transition_join.py")
    freeze = {"study": plan["study"], "binding_sha256": {str(p.relative_to(ROOT)): h for p,h in bound.items()},
              "files_sha256": {n: digest(HERE/n) for n in names}}
    return dispatch, source, freeze


def build(dispatch, source, marker):
    tick = Q(source["radius_tick_ms"])
    endpoint = source["last_attained_throughout"]
    lo, hi = endpoint["radius_ticks"], source["first_excluded_throughout"]["radius_ticks"]
    witness = endpoint["reserve"]["witness"]
    fields = ("count", "charge_AC_W", "dispatch_stock_AC_requirement_Wh", "reserve_W")
    return marker | {k: dispatch[k] for k in fields} | {"allowance_mAh_interval": source["allowance_corners_mAh"],
              "terminal_target_W_interval": [dispatch["pack_terminal_requirement_W"], dispatch["reserve_target_pack_W"]],
              "cap_V_interval": [Q(x)*Q(source["voltage_tick_V"]) for x in source["certified_cap_interval_ticks"]],
              "last_attained_radius_ms": lo*tick, "first_excluded_radius_ms": hi*tick,
              "grid_maximum_closed_throughout": hi == lo+1,
              "witness_signed_opening_offset_Ah": witness["signed_opening_offset_Ah"],
              "witness_terminal_power_lower_W": source["count"]*Q(witness["pair_minimum_mean_power_W"][0])}


def audit(dispatch, source, saved):
    a, b = source["allowance_corners_mAh"]
    floor = Q(dispatch["reserve_target_pack_W"])
    step = Q(source["radius_tick_ms"])
    unit = Q(source["endpoint_allowance_tick_mAh"])
    attained, excluded = source["last_attained_throughout"], source["first_excluded_throughout"]
    lo, hi = attained["radius_ticks"], excluded["radius_ticks"]
    need((lo, hi) == (source["tight_corner"]["last_attained_radius_ticks"], source["loose_corner"]["first_excluded_radius_ticks"])
         and attained["reserve"]["first_attained_allowance_ticks"]*unit <= a
         and excluded["base"]["last_excluded_allowance_ticks"]*unit >= b, "corner attainment and exclusion")
    w = attained["reserve"]["witness"]
    windows = w["windows"]
    need([p["cell"] for p in windows] == [1, 2], "paired windows")
    for p in windows:
        t = Q(p["nominal_start_ms"])
        need(list(map(Q, p["actual_start_interval_ms"])) == [t-lo*step, t+lo*step], "paired timing intervals")
    x, y = [list(map(Q, p["charge_extremes_Ah"])) for p in windows]
    l, u = y[0]-x[1], y[1]-x[0]
    offset = Q(w["signed_opening_offset_Ah"])
    need(list(map(Q, w["correction_interval_Ah"])) == [l,u] and l <= offset <= u and abs(offset)*1000 <= a
         and ceil(abs(offset)*1000/unit) == attained["reserve"]["first_attained_allowance_ticks"], "single robust offset")
    gap = max(max(Q(x[1])-Q(y[0]), Q(y[1])-Q(x[0])) for x,y in
              zip(*(p["downshifted_quarter_mean_intervals_A"] for p in windows), strict=True))
    need(gap == Q(w["nominal_worst_quarter_gap_A"])
         and gap+2*Q(dispatch["current_bias_bound_A"]) <= Q(dispatch["tolerance_A"]), "worst quarter current difference")
    power = sum(Q(p["minimum_mean_power_W"][0]) for p in windows)*source["count"]
    need(power == Q(saved["witness_terminal_power_lower_W"]) == Q(w["pair_minimum_mean_power_W"][0])*source["count"]
         and power >= floor and Q(saved["witness_signed_opening_offset_Ah"]) == offset, "attaining power and reserve")
    peak = max(Q(p["worst_peak_voltage_ticks"]) for p in windows)
    tick = Q(source["voltage_tick_V"])
    need(list(map(Q, source["certified_cap_interval_ticks"])) == [peak, source["cap_ticks"]]
         and list(map(Q, saved["cap_V_interval"])) == [peak*tick, source["cap_ticks"]*tick], "continuous cap transfer")
    need(saved["allowance_mAh_interval"] == [a,b] and list(map(Q, saved["terminal_target_W_interval"]))
         == [Q(dispatch["pack_terminal_requirement_W"]), floor] and Q(saved["last_attained_radius_ms"]) == lo*step
         and Q(saved["first_excluded_radius_ms"]) == hi*step and saved["grid_maximum_closed_throughout"] == (hi == lo+1)
         and saved["dispatch_stock_AC_requirement_Wh"] == dispatch["dispatch_stock_AC_requirement_Wh"], "common requirement bracket")
    return {"status": "PASS", "producer_json_only": True, "corner_certificates": 2,
            "continuous_cap_allowance_power_box": True, "grid_maximum_closed_throughout": hi == lo+1}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "capture", "replay", "audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    dispatch, source, method = bind()
    if args.action == "seal":
        need(not STUDY.parent.exists(), "fresh dispatch timing transition")
        claim(FREEZE, method)
        print(digest(FREEZE))
        return
    need(load(FREEZE) == method and digest(FREEZE) == args.freeze_sha256, "pinned dispatch transition method")
    marker = {"study": method["study"], "freeze_sha256": args.freeze_sha256}
    first = STUDY.with_name("first-attempt.json")
    if args.action == "capture":
        STUDY.parent.mkdir()
        claim(first, marker)
        claim(STUDY, build(dispatch, source, marker))
        print(digest(STUDY))
        return
    need(load(first) == marker and digest(STUDY) == args.study_sha256, "pinned dispatch transition result")
    if args.action == "replay":
        need(encode(build(dispatch, source, marker)) == STUDY.read_bytes(), "byte-identical timing transition replay")
        print(args.study_sha256)
    else:
        sys.stdout.buffer.write(encode(audit(dispatch, source, load(STUDY)) | {"study_sha256": args.study_sha256}))


if __name__ == "__main__":
    main()
