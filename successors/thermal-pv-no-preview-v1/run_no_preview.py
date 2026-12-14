"""Price the zero-solar guarantee and the loss of future solar preview."""

import argparse
from fractions import Fraction as Q
from functools import lru_cache
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("thermal-pv-total-import-v1")
sys.path.insert(0, str(PARENT))
import run_total_import as parent
from run_total_import import ARMS, CAPS, Tape, arguments, claim, digest, encode, need, profiles, read, span
from causal_reserve import evaluate as causal
from dispatch_import import evaluate as oracle
from grid_cap import minimum_cap

RECEIPT = OWNER / "docs/results/2026/12-02/thermal-pv-total-import-verification.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
FILES = ("README.md", "protocol.json", "causal_reserve.py", "run_no_preview.py", "audit_no_preview.py", "tests/test_reserve.py")


def bind(thermal_root, solar_root):
    plan = read(HERE / "protocol.json")
    need(digest(RECEIPT) == plan["total_import_receipt_sha256"], "pinned total-import receipt")
    accepted = read(RECEIPT)
    pins = accepted["files_sha256"]
    need(accepted["status"] == "PASS" and all(digest(OWNER / p) == h for p, h in pins.items()),
         "same audited prior schedule and evidence")
    context, method = parent.bind(thermal_root, solar_root)
    prefix = PARENT.relative_to(OWNER).as_posix()
    old = parent.recorded(parent.admission(method, pins[f"{prefix}/freeze.json"]), pins[f"{prefix}/results/study.json"])
    need(old["status"] == "PASS" and plan["site_paths"] == len(old["rows"])*len(ARMS)
         and plan["step_seconds"] == context[0]["clock_seconds"]
         and plan["steps_per_quarter"]*plan["step_seconds"] == 900
         and plan["slots_per_path"]*plan["step_seconds"] == 48*3600, "same inherited geometry, source and interval")
    frozen = {"study": plan["study"], "total_import_receipt_sha256": plan["total_import_receipt_sha256"],
              "files_sha256": {name: digest(HERE / name) for name in FILES}}
    return plan, context, old, frozen


def differences(dispatch, ideal):
    a = dispatch["grid_charge_AC_kWh"]-ideal["attaining_grid_charge_AC_kWh"]
    b = dispatch["local_charge_AC_kWh"]-ideal["attaining_local_charge_AC_kWh"]
    c = dispatch["closing_kWh"]-ideal["closing_kWh"]
    gap = dispatch["import_AC_kWh"]-ideal["minimum_total_import_AC_kWh"]
    need(gap == Q(19, 100)*a-Q(81, 100)*b+Q(9, 10)*c and gap >= 0,
         "same-cap import premium decomposes exactly")
    return {"import_premium_AC_kWh": gap, "extra_grid_charge_AC_kWh": a,
            "extra_local_charge_AC_kWh": b, "extra_terminal_stock_kWh": c}


def summarize(rows):
    def by_path(group):
        cases = [row["arms"][arm] for row in group for arm in ARMS]
        robust = [Q(c["no_solar"]["with_battery_kW"]) for c in cases]
        using = lambda field: [Q(c[field]["import_AC_kWh" if field == "causal" else "minimum_total_import_AC_kWh"]) for c in cases]
        outcomes = {"paths": len(cases), "no_solar_cap_kW": span(robust), "causal_import_AC_kWh": span(using("causal")),
                    "perfect_preview_import_AC_kWh": span(using("perfect_preview"))}
        for field in ("import_premium_AC_kWh", "extra_grid_charge_AC_kWh", "extra_local_charge_AC_kWh", "extra_terminal_stock_kWh"):
            values = [Q(c["comparison"][field]) for c in cases]
            outcomes[field] = span(values)
            if field == "import_premium_AC_kWh":
                outcomes["strict_import_premium_paths"] = sum(x > 0 for x in values)
        outcomes["inherited_caps"] = {}
        for name in CAPS:
            difference = [cap-Q(c["inherited_caps_kW"][name]) for cap, c in zip(robust, cases, strict=True)]
            outcomes["inherited_caps"][name] = {
                "guarantee_paths": sum(x <= 0 for x in difference),
                "added_cap_kW": span([max(0, x) for x in difference])}
        return outcomes

    return {"all_paths": by_path(rows),
            "by_forcing": {key: by_path([r for r in rows if r["forcing"] == key])
                           for key in sorted({r["forcing"] for r in rows})}}


def compute(plan, context, old, marker):
    plant = context[1][0][0]
    width = plan["steps_per_quarter"]
    cap_for = lru_cache(maxsize=32)(minimum_cap)
    rows = []
    for (days, tag, quarters, loads, limits, _), previous in zip(parent.paths(context, profiles), old["rows"], strict=True):
        need(list(days) == previous["dates"] and tag == previous["forcing"] and all(len(q) == width for q in quarters)
             and sum(map(len, quarters)) == plan["slots_per_path"], "same date, source path and ten-second support")
        arms = {}
        for arm in ARMS:
            scheduled = tuple(loads[arm])
            robust = cap_for(scheduled, plant)
            cap = robust["with_battery_kW"]
            tape = Tape(quarters, scheduled, plant)
            actual = causal(tape, scheduled, cap, plant, width)
            ideal = oracle(tape, cap, plant)
            need(cap >= limits[arm][CAPS[0]] and actual["peak_import_kW"] <= cap,
                 "guarantee includes the observed solar case")
            for name in CAPS:
                if cap == limits[arm][name]:
                    need(encode(ideal) == encode(previous["arms"][arm][name]), "same inherited oracle at matched cap")
            arms[arm] = {"no_solar": robust, "inherited_caps_kW": limits[arm],
                         "causal": actual, "perfect_preview": ideal, "comparison": differences(actual, ideal)}
        rows.append({"dates": days, "forcing": tag, "arms": arms})
    need(len(rows)*len(ARMS) == plan["site_paths"], "all paired model paths")
    return marker | {"source_counts": old["source_counts"], "rows": rows, "summary": summarize(rows)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    arguments(parser)
    parser.add_argument("action", choices=("seal", "capture", "replay", "audit"))
    parser.add_argument("--freeze-sha256")
    parser.add_argument("--study-sha256")
    args = parser.parse_args()
    plan, context, old, method = bind(args.thermal_root, args.solar_root)
    if args.action == "seal":
        need(not OUT.exists(), "fresh no-preview comparison")
        claim(FREEZE, method)
        print(digest(FREEZE))
        return
    need(digest(FREEZE) == args.freeze_sha256 and read(FREEZE) == method, "pinned no-preview method")
    marker = {"study": method["study"], "freeze_sha256": args.freeze_sha256}
    first, result = OUT / "first-attempt.json", OUT / "study.json"
    if args.action == "capture":
        OUT.mkdir()
        claim(first, marker)
        claim(result, compute(plan, context, old, marker))
        print(digest(result))
        return
    need(read(first) == marker and digest(result) == args.study_sha256, "pinned first no-preview capture")
    if args.action == "replay":
        need(result.read_bytes() == encode(compute(plan, context, old, marker)), "byte-identical no-preview replay")
        print(args.study_sha256)
    else:
        from audit_no_preview import audit
        out = audit(plan, context, old, marker, read(result))
        sys.stdout.buffer.write(encode(out | marker | {"study_sha256": args.study_sha256}))


if __name__ == "__main__":
    main()
