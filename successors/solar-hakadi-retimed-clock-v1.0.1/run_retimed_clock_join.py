"""Transfer retiming evidence with the original TalTech requirements."""

import argparse
from fractions import Fraction as Q
from itertools import pairwise, product
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
ROOT = OWNER.parent
HELPER = HERE.with_name("solar-hakadi-offset-voltage-v1") / "run_join.py"
PRIOR = OWNER / "docs/results/2026/12-04/solar-hakadi-shared-clock-verification.json"
BASELINE = HERE.with_name("solar-hakadi-shared-clock-v1") / "results/study.json"
STORAGE = ROOT / "storage-density"
PRODUCER = STORAGE / "successors/hakadi-charge-2c-retimed-clock-v1.1"
RECEIPT = STORAGE / "docs/results/2026/12-04/hakadi-charge-2c-retimed-clock-verification.json"
FREEZE = HERE / "freeze.json"
STUDY = HERE / "results/study.json"

sys.path.insert(0, str(HELPER.parent))
from run_join import claim, digest, encode, load, need


def bind():
    plan = load(HERE / "protocol.json")
    receipt, prior = load(RECEIPT), load(PRIOR)
    method, result = PRODUCER / "freeze.json", PRODUCER / "results/study.json"
    pins = {PRIOR: plan["prior_verification_sha256"], BASELINE: prior["study_sha256"],
            RECEIPT: plan["storage_verification_sha256"], method: receipt["freeze_sha256"],
            result: receipt["study_sha256"], HELPER: plan["helper_sha256"]}
    for path, want in pins.items():
        need(path.resolve() == path and path.is_relative_to(ROOT) and digest(path) == want, "confined pinned artifacts")
    for proof in (receipt, prior):
        audit = proof["independent_audit"]
        need(proof["status"] == audit["status"] == "PASS" and proof["exact_replay"] and proof["gitless"]
             and audit["study_sha256"] == proof["study_sha256"], "verified source result")
    base, source = load(BASELINE), load(result)
    need(source["study"] == load(method)["study"] == plan["storage_study"] and source["freeze_sha256"] == pins[method]
         and all(source[k] == base[k] for k in ("count", "opening_allowance_mAh"))
         and Q(source["reserve_W"]) == Q(base["reserve_W"])
         and source["terminal_target_W"] == base["reserve_target_pack_W"], "same fixed recharge scope")
    need(receipt["independent_audit"]["cases"] == len(source["cases"])
         and receipt["independent_audit"]["post_2c_samples"] == source["post_2c_samples"]
         and prior["independent_audit"]["fixed_pair_continuous_common_fraction_and_cap_transfer"],
         "audited case coverage")
    names = ("README.md", "protocol.json", "run_retimed_clock_join.py")
    freeze = {"study": plan["study"], "binding_sha256": {str(p.relative_to(ROOT)): h for p,h in pins.items()},
              "files_sha256": {n: digest(HERE/n) for n in names}}
    return plan, base, source, freeze


def interval(probe, excluded):
    return [probe["radius_ms"], excluded["radius_ms"] if excluded else None]


def bounds(cases, low_cap, high_cap, low_frac, high_frac, anchor):
    proven = [Q(anchor)]
    excluded = []
    for row in cases:
        cap, frac = Q(row["cap_V"]), Q(row["shared_fraction"])
        if cap <= low_cap and frac <= low_frac:
            proven.append(Q(row["last_attained"]["radius_ms"]))
        if cap >= high_cap and frac >= high_frac and row["first_excluded"]:
            excluded.append(Q(row["first_excluded"]["radius_ms"]))
    lower, upper = max(proven), min(excluded, default=None)
    need(upper is None or lower < upper, "consistent monotone bracket")
    return [lower, upper]


def build(plan, base, source, marker):
    caps = list(map(Q, base["cap_V_interval"]))
    fractions = list(map(Q, plan["shared_fractions"]))
    cases = source["cases"]
    anchor = source["fixed_pair_attained_ms"]
    bands = []
    for lo, hi in pairwise(fractions):
        bracket = bounds(cases, caps[0], caps[-1], lo, hi, anchor)
        bands.append({"shared_fraction_interval": [lo, hi], "radius_bracket_ms": bracket})
    rows = []
    for c in cases:
        cap, frac = Q(c["cap_V"]), Q(c["shared_fraction"])
        rows.append({"cap_V": cap, "shared_fraction": frac, "status": c["status"],
                     "radius_bracket_ms": interval(c["last_attained"], c["first_excluded"]),
                     "monotone_radius_bracket_ms": bounds(cases, cap, cap, frac, frac, anchor),
                     "starts_ms": c["last_attained"]["witness"]["starts_ms"]})
    fields = ("count", "opening_allowance_mAh", "reserve_W", "reserve_target_pack_W", "dispatch_stock_AC_requirement_Wh")
    return marker | {k: base[k] for k in fields} | {"cap_V_interval": base["cap_V_interval"],
        "fixed_pair_radius_bracket_ms": [source["fixed_pair_attained_ms"], source["fixed_pair_excluded_ms"]],
        "cases": rows, "continuous_fraction_and_cap_bands": bands}


def audit(plan, base, source, saved):
    caps = list(map(Q, base["cap_V_interval"]))
    fractions = list(map(Q, plan["shared_fractions"]))
    need([(Q(r["cap_V"]), Q(r["shared_fraction"])) for r in source["cases"]] == list(product(caps,fractions)),
         "all fixed comparison roles")
    reference = base["fixed_pair_bracket_all_common_fractions_and_caps"]
    need(source["fixed_pair_attained_ms"] == reference["last_attained_radius_ms"]
         and source["fixed_pair_excluded_ms"] == reference["first_excluded_radius_ms"], "fixed pair baseline")
    residual_limit = Q(reference["first_excluded_radius_ms"])
    step = Q(source["radius_step_ms"])
    replayed = {k: saved[k] for k in ("study", "freeze_sha256")}
    need(encode(build(plan, base, source, replayed)) == STUDY.read_bytes(), "same recorded dispatch transfer")
    for row in source["cases"]:
        cap, frac = Q(row["cap_V"]), Q(row["shared_fraction"])
        good, bad = row["last_attained"], row["first_excluded"]
        w = good["witness"]
        radius = Q(good["radius_ms"])
        u, v = map(Q, w["worst_gap_shifts_ms"])
        lo, hi = map(Q, w["correction_interval_Ah"])
        offset = Q(w["signed_opening_offset_Ah"])
        need(good["status"] == "attained" and good in row["probes"]
             and Q(w["worst_voltage_V_with_bias"]) <= cap
             and Q(w["worst_quarter_gap_A_with_bias"]) <= Q(source["tolerance_A"])
             and lo <= offset <= hi and abs(offset)*1000 <= base["opening_allowance_mAh"]
             and base["count"]*Q(w["pair_terminal_power_lower_W"]) >= Q(base["reserve_target_pack_W"])
             and (radius/step).denominator == 1 and max(abs(u),abs(v)) <= radius
             and abs(u-v) <= 2*(1-frac)*radius, "retimed dispatch threshold witness")
        if bad:
            limit = Q(bad["radius_ms"])
            need(bad["status"] == "excluded" and bad in row["probes"] and (limit/step).denominator == 1
                 and limit > radius and row["status"] == ("adjacent" if limit-radius == step else "unresolved"),
                 "valid exclusion and grid status")
            if bad.get("method") == "inherited_independent_residual":
                need(limit*(1-frac) >= residual_limit, "residual-radius exclusion")
            else:
                need(bad["remaining_rectangles"] == 0 and bad["witness"] is None, "no surviving start rectangle")
        else:
            need(row["status"] in {"unresolved", "right_censored"}, "no certified exclusion")
    return {"status": "PASS", "cases": len(source["cases"]), "continuous_bands": len(saved["continuous_fraction_and_cap_bands"]),
            "producer_json_only": True}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "capture", "replay", "audit"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    *inputs, method = bind()
    if args.action == "seal":
        need(not STUDY.parent.exists(), "fresh retiming comparison")
        claim(FREEZE, method)
        print(digest(FREEZE))
        return
    need(load(FREEZE) == method and digest(FREEZE) == args.freeze_sha256, "pinned dispatch retimed-clock method")
    marker = {"study": method["study"], "freeze_sha256": args.freeze_sha256}
    first = STUDY.with_name("first-attempt.json")
    if args.action == "capture":
        STUDY.parent.mkdir()
        claim(first, marker)
        claim(STUDY, build(*inputs, marker))
        print(digest(STUDY))
        return
    need(load(first) == marker and digest(STUDY) == args.study_sha256, "pinned dispatch retimed-clock result")
    if args.action == "replay":
        need(encode(build(*inputs, marker)) == STUDY.read_bytes(), "byte-identical retimed dispatch replay")
        print(args.study_sha256)
    else:
        sys.stdout.buffer.write(encode(audit(*inputs, load(STUDY)) | {"study_sha256": args.study_sha256}))


if __name__ == "__main__":
    main()
