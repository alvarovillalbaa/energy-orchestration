"""Audit transfer of the shared-clock comparison to the archived dispatch."""

import argparse
from fractions import Fraction as Q
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
ROOT = OWNER.parent
HELPER = HERE.with_name("solar-hakadi-offset-voltage-v1") / "run_join.py"
DISPATCH = OWNER / "docs/results/2026/12-03/solar-hakadi-charge-2c-origin-offset-sizing.json"
PRIOR = OWNER / "docs/results/2026/12-03/solar-hakadi-jitter-transition-verification.json"
BASELINE = HERE.with_name("solar-hakadi-jitter-transition-v1") / "results/study.json"
STORAGE = ROOT / "storage-density"
PRODUCER = STORAGE / "successors/hakadi-charge-2c-shared-clock-v1.0.1"
RECEIPT = STORAGE / "docs/results/2026/12-04/hakadi-charge-2c-shared-clock-verification.json"
FREEZE = HERE / "freeze.json"
STUDY = HERE / "results/study.json"

sys.path.insert(0, str(HELPER.parent))
from run_join import claim, digest, encode, load, need


def bind():
    plan = load(HERE / "protocol.json")
    proof, prior = load(RECEIPT), load(PRIOR)
    method, result = PRODUCER / "freeze.json", PRODUCER / "results/study.json"
    pins = {DISPATCH: plan["dispatch_sha256"], RECEIPT: plan["storage_verification_sha256"],
            PRIOR: plan["prior_verification_sha256"], BASELINE: prior["study_sha256"],
            method: proof["freeze_sha256"], result: proof["study_sha256"], HELPER: plan["helper_sha256"]}
    for path, want in pins.items():
        need(path.resolve() == path and path.is_relative_to(ROOT) and digest(path) == want, "confined pinned artifacts")
    for report in (proof, prior):
        audit = report["independent_audit"]
        need(report["status"] == audit["status"] == "PASS" and report["gitless"] and report["exact_replay"]
             and audit["study_sha256"] == report["study_sha256"], "verified predecessor or producer")
    dispatch, base, source = load(DISPATCH), load(BASELINE), load(result)
    keys = ("count", "voltage_tick_V", "charge_window_ms", "quarter_ms", "current_bias_bound_A", "voltage_bias_bound_V",
            "tolerance_A", "reserve_W", "preceding_discharge_label_C")
    need(source["study"] == load(method)["study"] == plan["storage_study"] and source["freeze_sha256"] == pins[method]
         and all(Q(source[k]) == Q(dispatch[k]) for k in keys)
         and dispatch["cells_per_series_string"] == 2 and dispatch["status"] == "PASS"
         and dispatch["kind"] == "post_2c_archive_minimum_opening_charge_offset", "same producer and dispatch scope")
    need(source["post_2c_samples"] == proof["independent_audit"]["post_2c_samples"]
         and len(source["cases"]) == proof["independent_audit"]["cases"]
         and source["opening_allowance_mAh"] == base["allowance_mAh_interval"][0], "audited source scope")
    need(base["dispatch_stock_AC_requirement_Wh"] == dispatch["dispatch_stock_AC_requirement_Wh"]
         and [r["radius_ms"] for r in source["independent_anchors"]]
             == [base["last_attained_radius_ms"], base["first_excluded_radius_ms"]], "same independent baseline")
    terminal = Q(dispatch["charge_AC_W"])*Q(dispatch["charge_efficiency"])
    need(terminal == Q(source["base_pack_terminal_requirement_W"]) == Q(dispatch["pack_terminal_requirement_W"])
         and terminal+Q(dispatch["reserve_W"]) == Q(dispatch["reserve_target_pack_W"]), "same pack terminal requirements")
    files = ("README.md", "protocol.json", "run_shared_clock_join.py")
    freeze = {"study": plan["study"], "binding_sha256": {str(p.relative_to(ROOT)): h for p,h in pins.items()},
              "files_sha256": {n: digest(HERE/n) for n in files}}
    return plan, dispatch, base, source, freeze


def build(plan, dispatch, base, source, marker):
    rows = []
    scope = ("shared_fraction", "cap_V", "status", "any_start_first_excluded_at_or_above_ms")
    for case in source["cases"]:
        row = {key: case[key] for key in scope}
        row["attained_radius_ms"] = case["attained"]["radius_ms"]
        row["attained_terminal_power_lower_W"] = case["attained"]["terminal_power_enclosure_W"][0]
        row["attained_opening_offset_Ah"] = case["attained"]["signed_opening_offset_Ah"]
        row["attained_independent_component_ms"] = Q(row["attained_radius_ms"])*(1-Q(row["shared_fraction"]))
        excluded = case["excluded"]
        row["fixed_pair_excluded_radius_ms"] = excluded["radius_ms"] if excluded else None
        row["fixed_pair_exclusion_constraints"] = excluded["failures"] if excluded else []
        rows.append(row)
    fields = ("count", "charge_AC_W", "dispatch_stock_AC_requirement_Wh", "reserve_W")
    good, bad = source["independent_anchors"]
    band = {"last_attained_radius_ms": good["radius_ms"], "first_excluded_radius_ms": bad["radius_ms"],
            "common_shift_ms": bad["worst_gap_shifts_ms"][0], "violating_quarter": bad["worst_quarter"]}
    return marker | {k: dispatch[k] for k in fields} | {"cap_V_interval": base["cap_V_interval"],
        "storage_study": plan["storage_study"], "opening_allowance_mAh": source["opening_allowance_mAh"],
        "reserve_target_pack_W": dispatch["reserve_target_pack_W"],
        "fixed_pair_bracket_all_common_fractions_and_caps": band, "cases": rows}


def audit(plan, dispatch, base, source, saved):
    floor = Q(dispatch["reserve_target_pack_W"])
    tolerance = Q(dispatch["tolerance_A"])
    allowance = Q(source["opening_allowance_mAh"], 1000)
    reference = Q(base["first_excluded_radius_ms"])
    grid = Q(source["radius_step_ms"])
    fractions = list(map(Q, plan["shared_fractions"]))
    expected = [(Q(c), s) for c in base["cap_V_interval"] for s in fractions]
    need([(Q(r["cap_V"]), Q(r["shared_fraction"])) for r in source["cases"]] == expected, "complete registered scope")
    need(encode(build(plan, dispatch, base, source, {k: saved[k] for k in ("study", "freeze_sha256")}))
         == STUDY.read_bytes(), "same recorded dispatch transfer")
    good, bad = source["independent_anchors"]
    a, b = Q(good["radius_ms"]), Q(bad["radius_ms"])
    lo, hi = map(Q, good["correction_interval_Ah"])
    offset = Q(good["signed_opening_offset_Ah"])
    u, v = map(Q, bad["worst_gap_shifts_ms"])
    need(a < b and good["status"] == "attained" and not good["failures"]
         and lo <= offset <= hi and abs(offset) <= allowance
         and Q(good["worst_voltage_V_with_bias"]) <= min(cap for cap, _ in expected)
         and Q(good["terminal_power_enclosure_W"][0]) >= floor
         and Q(good["worst_quarter_gap_A_with_bias"]) <= tolerance
         and u == v and abs(u) <= b and Q(bad["worst_quarter_gap_A_with_bias"]) > tolerance,
         "independent lower square and universal common-shift exclusion")
    for row, s in zip(source["cases"], (s for _,s in expected), strict=True):
        cap = Q(row["cap_V"])
        attained, excluded = row["attained"], row["excluded"]
        radius = Q(attained["radius_ms"])
        lower, upper = map(Q, attained["terminal_power_enclosure_W"])
        lo, hi = map(Q, attained["correction_interval_Ah"])
        offset = Q(attained["signed_opening_offset_Ah"])
        need(lo <= offset <= hi and abs(offset) <= allowance and floor <= lower <= upper
             and Q(attained["worst_quarter_gap_A_with_bias"]) <= tolerance
             and Q(attained["worst_voltage_V_with_bias"]) <= cap
             and attained["status"] == "attained" and not attained["failures"], "all attained dispatch conditions")
        for endpoint in (attained, excluded) if excluded else (attained,):
            u, v = map(Q, endpoint["worst_gap_shifts_ms"])
            a = Q(endpoint["radius_ms"])
            need(0 <= a <= Q(source["radius_limit_ms"]) and (a/grid).denominator == 1
                 and max(abs(u), abs(v)) <= a and abs(u-v) <= 2*(1-s)*a, "timing witness lies inside the registered strip")
        bound = row["any_start_first_excluded_at_or_above_ms"]
        if s == 1:
            need(bound is None, "no inherited exclusion for pure common shift")
        else:
            need(Q(bound)*(1-s) == reference and radius*(1-s) < reference, "inherited square exclusion")
        if excluded:
            lo, hi = map(Q, excluded["correction_interval_Ah"])
            power = Q(excluded["terminal_power_enclosure_W"][1])
            failed = [name for name, violates in (
                ("quarter_current", Q(excluded["worst_quarter_gap_A_with_bias"]) > tolerance),
                ("voltage", Q(excluded["worst_voltage_V_with_bias"]) > cap),
                ("opening_charge", max(lo, -allowance) > min(hi, allowance)),
                ("terminal_power", power < floor),
            ) if violates]
            gap = Q(excluded["radius_ms"])-radius
            need(excluded["status"] == "excluded" and gap > 0 and failed and failed == excluded["failures"]
                 and row["status"] == ("adjacent" if gap == grid else "unresolved"), "literal endpoint exclusions")
        elif row["status"] == "right_censored":
            need(radius == Q(source["radius_limit_ms"]), "search ended at the registered limit")
        else:
            need(row["status"] == "unresolved", "no certified terminal exclusion")
    return {"status": "PASS", "cases": len(source["cases"]), "producer_json_only": True,
            "fixed_pair_continuous_common_fraction_and_cap_transfer": True,
            "independent_square_transfers": sum(s < 1 for _,s in expected)}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "capture", "replay", "audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    *inputs, method = bind()
    if args.action == "seal":
        need(not STUDY.parent.exists(), "fresh shared-clock comparison")
        claim(FREEZE, method)
        print(digest(FREEZE))
        return
    need(load(FREEZE) == method and digest(FREEZE) == args.freeze_sha256, "pinned dispatch shared-clock method")
    marker = {"study": method["study"], "freeze_sha256": args.freeze_sha256}
    first = STUDY.with_name("first-attempt.json")
    if args.action == "capture":
        STUDY.parent.mkdir()
        claim(first, marker)
        claim(STUDY, build(*inputs, marker))
        print(digest(STUDY))
        return
    need(load(first) == marker and digest(STUDY) == args.study_sha256, "pinned dispatch shared-clock result")
    if args.action == "replay":
        need(encode(build(*inputs, marker)) == STUDY.read_bytes(), "byte-identical dispatch replay")
        print(args.study_sha256)
    else:
        sys.stdout.buffer.write(encode(audit(*inputs, load(STUDY)) | {"study_sha256": args.study_sha256}))


if __name__ == "__main__":
    main()
