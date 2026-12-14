"""Join independently checked cutoff-grid work to both TalTech capacity bounds."""

import argparse
from collections import Counter, defaultdict
from fractions import Fraction as Q
from itertools import product
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
WORKSPACE = OWNER.parent
STORAGE = WORKSPACE / "storage-density"
SOLAR = WORKSPACE / "solar-capture"
PARENT = OWNER / "docs/results/2026/12-02/solar-hakadi-fixed-cutoff-verification.json"
PREVIOUS = OWNER / "successors/solar-hakadi-fixed-cutoff-v1/results/study.json"
REQUEST = PREVIOUS.parents[1] / "request.json"
BASE = OWNER / "successors/solar-hakadi-continuous-cutoff-v1/request.json"
PROOF = STORAGE / "docs/results/2026/12-03/hakadi-grid-stock-verification.json"
STOCK = STORAGE / "successors/hakadi-grid-stock-v1/results/study.json"
BAND = STORAGE / "successors/hakadi-fixed-cutoff-band-v1/results/study.json"
DISPATCH = SOLAR / "successors/pv-slew-hakadi-threshold-v1.1/results/study.json"
DISPATCH_PROOF = SOLAR / "docs/results/2026/12-02/pv-slew-hakadi-threshold-verification.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"

sys.path.insert(0, str(OWNER / "tools"))
from verify_no_preview_export import digest, need, read
from solar_hakadi_continuous_request import encoded


def claim(path, value):
    with path.open("xb") as stream:
        stream.write(encoded(value))


def bind():
    plan = read(HERE / "protocol.json")
    prior, proof = read(PARENT), read(PROOF)
    need(digest(PARENT) == plan["fixed_cutoff_receipt_sha256"] and prior["status"] == "PASS"
         and prior["exact_replay"] and prior["producer_json_only"], "pinned previous artifact-only consumer")
    need(digest(PROOF) == plan["grid_stock_receipt_sha256"] and proof["status"] == proof["independent_audit"]["status"] == "PASS"
         and proof["byte_identical_replay"] and proof["independent_audit"]["grid_rows_checked"] == 60, "pinned producer verification")
    files = {WORKSPACE / name: pin for name, pin in prior["files_sha256"].items()}
    files.update({PARENT: digest(PARENT), PROOF: digest(PROOF), STOCK: proof["study_sha256"]})
    for path, pin in files.items():
        need(path.resolve() == path and path.is_relative_to(WORKSPACE) and ".git" not in path.relative_to(WORKSPACE).parts
             and digest(path) == pin, "confined pinned artifact")
    stock, request, base, dispatch = read(STOCK), read(REQUEST), read(BASE), read(DISPATCH)
    dispatch_proof = read(DISPATCH_PROOF)
    need(digest(PREVIOUS) == prior["certificate_sha256"] and digest(REQUEST) == stock["request_sha256"] == proof["request_sha256"]
         and stock["freeze_sha256"] == proof["freeze_sha256"] and read(PREVIOUS)["request_sha256"] == digest(REQUEST),
         "same audited cutoff experiment")
    need(digest(DISPATCH) == dispatch_proof["study_sha256"] and dispatch_proof["status"] == "PASS"
         and dispatch["stock_boundary"] == "AC_deliverable" and dispatch["runs"] == 100
         and dispatch["AC_converter_W"] == base["AC_discharge_W"], "same verified solar dispatch and AC units")
    need(stock["units"] == {"cutoff": "uV", "power": "terminal_nW_per_series_pair", "work": "terminal_nWh_per_series_pair"}
         and stock["persistence_interval_equivalent_ms"] == request["persistence_interval_equivalent_ms"], "exact producer unit and timer binding")
    method = {"study": plan["study"], "binding_sha256": {str(p.relative_to(WORKSPACE)): pin for p, pin in files.items()},
              "files_sha256": {name: digest(HERE / name) for name in ("README.md", "protocol.json", "run_join.py")}}
    return (stock, request, base, dispatch, read(BAND), read(PREVIOUS)), method


def build(stock, request, base, dispatch, band, previous, marker):
    lower, witnessed = map(Q, dispatch["minimum_capacity_Wh"])
    power, eta = map(Q, (base["AC_discharge_W"], base["discharge_efficiency"]))
    need(0 < lower <= witnessed, "ordered dispatch bounds")
    for role, expected in (("necessary", lower), ("witnessed", witnessed)):
        need({Q(row["required_AC_Wh"]) for row in base["queries"] if row["stock_role"] == role} == {expected},
             "identical stock bounds to the fixed-cutoff request")
    keys = [(r, n, s, h) for r, ns in sorted(request["counts_by_rate_C"].items())
            for n, s, h in product(ns, request["programmed_cutoff_grids_mV"], request["extra_common_offset_halfwidths_uV"])]
    rows = []
    grouped = defaultdict(dict)
    for p, (rate, count, grid, radius) in zip(stock["rows"], keys, strict=True):
        need(tuple(p[k] for k in ("rate_C", "strings", "grid_mV", "extra_halfwidth_uV")) == (rate, count, grid, radius),
             "exact rate, grid, count and tolerance coverage")
        factor = eta*count/10**9
        lo, hi = (v*factor for v in p["terminal_work_nWh"])
        cut = p["programmed_cutoff_uV"]
        evidence = band["rates"][rate]
        threshold = evidence["counts"][str(count)]["power"]
        failing_ac = evidence["probes"]["power"][str(threshold["fail_uV"])]["resource"][1]*factor
        need(failing_ac < power <= p["terminal_power_nW"][0]*factor and 0 <= lo <= hi and cut % (grid*1000) == 0
             and cut-grid*1000-radius <= threshold["fail_uV"] < threshold["pass_uV"] <= cut-radius,
             "checked power floor, grid optimality and exact conversion")
        status = "witnessed" if lo >= witnessed else "excluded" if hi < lower else "dispatch_open"
        old = previous["rates"][rate]["grid_requirements"][str(grid)][str(radius)]["status_by_count"][str(count)]
        need((old != "proved" or status == "witnessed") and (old != "excluded" or hi < witnessed),
             "consistent with prior witness-only classification")
        grouped[rate, grid, radius][count] = status
        rows.append({"rate_C": rate, "strings": count, "grid_mV": grid, "extra_halfwidth_uV": radius,
                     "programmed_cutoff_uV": cut, "maximum_robust_AC_stock_Wh": [str(lo), str(hi)], "status": status,
                     "witness_stock_saving_required_Wh": [str(max(Q(0), witnessed-hi)), str(max(Q(0), witnessed-lo))]})
    counts = []
    for (rate, grid, radius), statuses in sorted(grouped.items()):
        feasible = min((n for n, s in statuses.items() if s == "witnessed"), default=None)
        possible = min((n for n, s in statuses.items() if s != "excluded"), default=None)
        counts.append({"rate_C": rate, "grid_mV": grid, "extra_halfwidth_uV": radius, "minimum_strings_lower": possible,
                       "minimum_strings_upper": feasible, "minimum_strings_proved": feasible if feasible == possible else None})
    return marker | {"status": "PASS", "AC_discharge_W": str(power), "dispatch_capacity_Wh": [str(lower), str(witnessed)],
                     "source_cases": len(rows), "counts": counts, "rows": rows, "statuses": Counter(r["status"] for r in rows)}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "capture", "replay"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    inputs, method = bind()
    if args.action == "seal":
        need(not OUT.exists(), "fresh grid stock join")
        claim(FREEZE, method)
        print(digest(FREEZE))
        return
    need(digest(FREEZE) == args.freeze_sha256 and read(FREEZE) == method, "pinned grid stock join method")
    marker = {"study": method["study"], "freeze_sha256": args.freeze_sha256}
    first, result = OUT / "first-attempt.json", OUT / "study.json"
    if args.action == "capture":
        OUT.mkdir()
        claim(first, marker)
        claim(result, build(*inputs, marker))
        print(digest(result))
        return
    need(read(first) == marker and digest(result) == args.study_sha256, "pinned grid stock join result")
    need(encoded(build(*inputs, marker)) == result.read_bytes(), "byte-identical artifact-only grid stock join")
    print(args.study_sha256)


if __name__ == "__main__":
    main()
