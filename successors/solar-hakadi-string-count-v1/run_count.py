"""Screen whole series strings against exact TalTech capacity certificates."""

import argparse
from fractions import Fraction as Q
from math import ceil
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
ROOT = OWNER.parent
FREEZE = HERE/"freeze.json"
OUT = HERE/"results"
sys.path.insert(0, str(HERE.with_name("solar-hakadi-series-v1")))
from run_series_screen import claim, digest, encode, load, require


def bind():
    plan = load(HERE/"protocol.json")
    reader = plan["reader"]
    require(digest(OWNER/reader["path"]) == reader["sha256"], "pinned inherited reader")
    data, proofs = {}, {}
    for role, pin in plan["inputs"].items():
        src = ROOT/pin["owner"]
        receipt, study = (src/pin[x] for x in ("receipt", "study"))
        require(digest(receipt) == pin["receipt_sha256"] and digest(study) == pin["study_sha256"],
                "pinned producer study and receipt")
        proof, result = load(receipt), load(study)
        require(proof["status"] == proof["independent_audit"]["status"] == "PASS"
                and proof["byte_identical_replay"]
                and proof["study_sha256"] == proof["independent_audit"]["study_sha256"] == pin["study_sha256"]
                and proof["freeze_sha256"] == result["freeze_sha256"], "verified producer identity and audit")
        data[role], proofs[role] = result, proof["independent_audit"]
    fixed, revised, series = (data[k] for k in ("fixed", "rescheduled", "series"))
    require(fixed["study"] == "en01/pv-slew-lossy-stock/1.0.0"
            and revised["study"] == "en01/pv-slew-stock-reoptimization/1.1.0"
            and series["study"] == "en02/hakadi-series-window/1.0.0"
            and fixed["units"] == {"native_interval": "s", "power": "W", "stock": "Wh"}
            and revised["stock_boundary"] == "AC_deliverable"
            and fixed["topology"] == "above_cap" and fixed["native_interval_s"] == 10,
            "registered model versions and energy boundaries")
    ratings = fixed["ratings"]["inherited"]
    power = Q(fixed["mandatory_AC_discharge_W"])
    ce, de = Q(fixed["charge_efficiency"]), Q(fixed["discharge_efficiency"])
    lo, hi = map(Q, revised["minimum_capacity_Wh"])
    baseline = Q(ratings["usable_deliverable_Wh"])
    require(0 < lo <= hi < baseline == Q(revised["frozen_capacity_Wh"])
            and revised["minimum_capacity_Wh"] == proofs["rescheduled"]["minimum_capacity_Wh"]
            and len(fixed["rows"]) == revised["runs"] == proofs["rescheduled"]["runs_checked"]
            == proofs["fixed"]["runs_checked"] == 100
            and 0 <= Q(revised["maximum_run_shortfall_Wh"]) <= Q("0.001")
            and ce == de == Q(9, 10) and ce*de == Q(revised["round_trip_efficiency"])
            and power == Q(ratings["AC_charge_W"]) == Q(revised["AC_converter_W"]) == 1015
            and Q(fixed["terminal_discharge_W"])*de == power
            and Q(ratings["terminal_usable_Wh"])*de == baseline, "same cohort, ratings and discharge conversion")
    inputs = {"power": power, "efficiency": de,
              "capacities": {"fixed": baseline, "rescheduled_lower": lo, "rescheduled_witness": hi}}
    a, b, step = plan["cutoffs_mV"]
    grid = list(range(a, b+1, step))
    require(set(series["rates"]) == set(plan["rates"])
            and proofs["series"]["windows_audited"] == len(grid)*len(plan["rates"]), "complete audited series grid")
    traces = {}
    for rate in plan["rates"]:
        rows = series["rates"][rate]["cases"]
        require([r["cutoff_mV"] for r in rows] == grid, "complete registered cutoff sequence")
        rows = [(r["cutoff_mV"], Q(r["common_power_floor_W"])*de,
                 *[Q(w, 10**9)*de for w in r["minimum_work_nWh"]]) for r in rows]
        require(all(p > 0 and 0 < l <= u for _, p, l, u in rows)
                and all(a[1] < b[1] and a[2] >= b[2] and a[3] >= b[3] for a, b in zip(rows, rows[1:])),
                "ascending floor and nonincreasing worst-work bounds")
        traces[rate] = rows
    files = ("README.md", "protocol.json", "run_count.py", "audit_count.py", "tests/test_count.py")
    method = {"study": plan["study"], "inputs": plan["inputs"], "reader": reader,
              "files_sha256": {p: digest(HERE/p) for p in files}}
    return plan, inputs, traces, method


def match(power, capacity, rows):
    profile = [[c, ceil(max(power/p, capacity/u)), ceil(max(power/p, capacity/l))] for c, p, l, u in rows]
    opt_low, opt_high = (min(r[i] for r in profile) for i in (1, 2))
    eligible = [r[0] for r in profile if r[2] == opt_high]
    possible = [r[0] for r in profile if r[1] == opt_low]
    reserves = [(1-max(power/(opt_high*p), capacity/(opt_high*l)), c) for c, p, l, _ in rows if c in eligible]
    margin, best_cutoff = max(reserves, key=lambda val: (val[0], -val[1]))
    return {"by_cutoff": profile, "minimum_strings": [opt_low, opt_high], "minimum_possible_cutoffs_mV": possible,
            "minimum_guaranteed_cutoffs_mV": eligible,
            "best_uniform_resource_derating": {"fraction": margin, "cutoff_mV": best_cutoff}}


def compute(plan, inputs, traces, marker):
    power, de, cases = (inputs[k] for k in ("power", "efficiency", "capacities"))
    result = {}
    for rate, rows in traces.items():
        matched = {k: match(power, cap, rows) for k, cap in cases.items()}
        first = ceil(power/rows[-1][1])
        last = matched["fixed"]["minimum_strings"][1]
        frontier = []
        for n in range(first, last+1):
            c, _, lo, hi = next(r for r in rows if n*r[1] >= power)
            frontier.append([n, c, n*lo, n*hi])
        result[rate] = {"cases": matched, "stock_thresholds_by_string_count": frontier}
    return marker | {"AC_discharge_W": power, "discharge_efficiency": de, "AC_deliverable_cases_Wh": cases,
                     "units": plan["units"], "rates": result}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("seal", "capture", "replay", "audit"))
    parser.add_argument("--freeze-sha256")
    parser.add_argument("--study-sha256")
    args = parser.parse_args()
    plan, inputs, traces, method = bind()
    if args.action == "seal":
        require(not OUT.exists(), "fresh string-count study")
        claim(FREEZE, method)
        print(digest(FREEZE))
        return
    require(load(FREEZE) == method and digest(FREEZE) == args.freeze_sha256, "pinned string-count method")
    marker = {"study": plan["study"], "freeze_sha256": args.freeze_sha256}
    first, result = OUT/"first-attempt.json", OUT/"study.json"
    if args.action == "capture":
        OUT.mkdir()
        claim(first, marker)
    else:
        require(load(first) == marker and digest(result) == args.study_sha256, "pinned first string-count result")
    if args.action == "audit":
        from audit_count import audit
        print(encode(audit(plan, inputs, traces, marker, load(result)) | {"study_sha256": args.study_sha256}).decode(), end="")
        return
    value = compute(plan, inputs, traces, marker)
    if args.action == "capture":
        claim(result, value)
    else:
        require(result.read_bytes() == encode(value), "byte-identical string-count replay")
    print(digest(result))


if __name__ == "__main__":
    main()
