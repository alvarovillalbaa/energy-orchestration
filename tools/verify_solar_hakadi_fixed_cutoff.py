"""Join fixed cutoff bands to the TalTech AC requirement without producer code."""

import argparse
from fractions import Fraction as Q
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from verify_no_preview_export import OWNER, WORKSPACE, WRAPPER, digest, need, read
from solar_hakadi_continuous_request import encoded, request as dispatch_request
from verify_solar_hakadi_persistence import verify as prior_certificate

HERE = OWNER / "successors/solar-hakadi-fixed-cutoff-v1"
REQUEST = HERE / "request.json"
PRIOR = OWNER / "docs/results/2026/12-02/solar-hakadi-persistence-verification.json"
BASE = OWNER / "successors/solar-hakadi-continuous-cutoff-v1/request.json"
STORAGE = WORKSPACE / "storage-density"
PROOF = STORAGE / "docs/results/2026/12-02/hakadi-fixed-cutoff-band-verification.json"
BANDS = STORAGE / "successors/hakadi-fixed-cutoff-band-v1/results/study.json"


def interval(probes, boundaries, domain, power, work, factor):
    for role, needed in (("power", power), ("work", work)):
        endpoints = boundaries[role]
        fail, good = (endpoints[key] for key in ("fail_uV", "pass_uV"))
        a, b = sorted((fail, good))
        need(domain[0] <= a < b <= domain[1] and (fail < good) == (role == "power"), "correct monotone boundary orientation")
        need(probes[role][str(fail)]["resource"][1]*factor < needed <= probes[role][str(good)]["resource"][0]*factor,
             "strict outer failure and verified inner supply in AC units")
    p, e = (boundaries[role] for role in ("power", "work"))
    return (p["pass_uV"], e["pass_uV"]), (p["fail_uV"], e["fail_uV"])


def grid_margins(domain, steps, inner, outer):
    summary = {}
    for step in steps:
        grid = step*1000
        start = ((domain[0]+grid-1)//grid)*grid
        choices = range(start, domain[1]+1, grid)
        feasible = [(min(c-inner[0], inner[1]-c), -c) for c in choices if inner[0] <= c <= inner[1]]
        margin, neg_cutoff = max(feasible, default=(None, None))
        optimistic = max((min(c-outer[0], outer[1]-c) for c in choices if outer[0] < c < outer[1]), default=None)
        need(margin is None or optimistic is not None and margin < optimistic, "outer grid bound contains the verified witness")
        summary[str(step)] = {"guaranteed_extra_halfwidth_uV": margin, "strict_upper_extra_halfwidth_uV": optimistic,
                              "programmed_witness_uV": -neg_cutoff if neg_cutoff is not None else None}
    return summary


def required_counts(policies, steps, tolerances):
    decisions = {}
    for step in map(str, steps):
        decisions[step] = {}
        for tolerance in tolerances:
            states = {}
            for count, bands in policies.items():
                marks = bands["grids_mV"][step]
                lo, hi = (marks[key] for key in ("guaranteed_extra_halfwidth_uV", "strict_upper_extra_halfwidth_uV"))
                states[count] = ("proved" if lo is not None and tolerance <= lo else
                                 "excluded" if hi is None or hi <= tolerance else "undetermined")
            attainable = [int(n) for n, state in states.items() if state == "proved"]
            smallest = min(attainable, default=None)
            minimal = smallest is not None and all(state == "excluded" for n, state in states.items() if int(n) < smallest)
            decisions[step][str(tolerance)] = {"status_by_count": states, "smallest_certified_count": smallest,
                                              "minimal_count_at_witness_stock": smallest if minimal else None}
    return decisions


def build(proof_pin):
    req = read(REQUEST)
    need(digest(PROOF) == proof_pin, "pinned producer verifier receipt")
    proof, evidence = read(PROOF), read(BANDS)
    need(proof["status"] == proof["independent_audit"]["status"] == "PASS" and proof["byte_identical_replay"]
         and digest(BANDS) == proof["study_sha256"] == proof["independent_audit"]["study_sha256"]
         and evidence["freeze_sha256"] == proof["freeze_sha256"]
         and digest(REQUEST) == proof["request_sha256"] == evidence["request_sha256"], "same accepted payload and request")
    need(evidence["units"] == {"nominal_cutoff": "uV", "power": "terminal_nW_per_series_pair", "work": "terminal_nWh_per_series_pair"},
         "per-series-pair producer units")
    need(digest(PRIOR) == req["parent_sha256"] and digest(BASE) == req["base_request_sha256"], "pinned original study and AC requirement")
    previous = prior_certificate()
    base = dispatch_request()
    need(PRIOR.read_bytes() == encoded(previous) and BASE.read_bytes() == encoded(base), "reproduced original demands and persistence bounds")
    power, eta = map(Q, (base["AC_discharge_W"], base["discharge_efficiency"]))
    domain = tuple(int(Q(value)*10**6) for value in base["cutoff_domain_V"])
    steps = req["programmed_cutoff_grids_mV"]
    tolerances = req["extra_common_offset_halfwidths_uV"]
    rates = {}
    witnesses = set()
    need(req["counts_by_rate_C"].keys() == previous["rates"].keys() == evidence["rates"].keys(), "complete rate roster")
    for rate, counts in sorted(req["counts_by_rate_C"].items()):
        n = previous["rates"][rate]["minimum_strings"]
        need(counts == [n, n+1] and Q(previous["rates"][rate]["smaller_count_exclusion"]["retention_lower_bound"]) > 1,
             "smaller count already fails at the necessary stock")
        stock, = [Q(row["required_AC_Wh"]) for row in base["queries"] if row["rate"] == rate and row["stock_role"] == "witnessed"]
        witnesses.add(stock)
        row = evidence["rates"][rate]
        need(row["counts"].keys() == set(map(str, counts)), "same requested counts")
        cases = {}
        for count in counts:
            factor = eta*count/10**9
            data = row["counts"][str(count)]
            inner, outer = interval(row["probes"], data, domain, power, stock, factor)
            need(outer[0] < inner[0] <= inner[1] < outer[1], "nonempty certified fixed cutoff interval")
            lower = Q(inner[1]-inner[0], 2)
            upper = Q(outer[1]-outer[0], 2)
            cases[str(count)] = {"inner_closed_uV": inner, "outer_open_uV": outer,
                                 "continuous_extra_halfwidth_uV": [str(lower), str(upper)],
                                 "continuous_center_witness_uV": str(Q(sum(inner), 2)),
                                 "grids_mV": grid_margins(domain, steps, inner, outer)}
        rates[rate] = {"witnessed_stock_AC_Wh": str(stock), "counts": cases, "grid_requirements": required_counts(cases, steps, tolerances)}
    need(len(witnesses) == 1, "same stock at either rate")
    files = previous["files_sha256"] | {str(p.relative_to(WORKSPACE)): digest(p) for p in
            (PRIOR, BASE, REQUEST, PROOF, BANDS, Path(__file__).resolve())}
    return {"study": req["request"], "status": "PASS", "request_sha256": digest(REQUEST),
            "producer_receipt_sha256": proof_pin, "producer_study_sha256": digest(BANDS), "AC_discharge_W": str(power),
            "persistence_interval_equivalent_ms": req["persistence_interval_equivalent_ms"], "rates": rates, "files_sha256": files}


def export(certificate, path, python):
    files = {WORKSPACE / name: pin for name, pin in certificate["files_sha256"].items()} | {path: digest(path)}
    need(sum(p.stat().st_size for p in files) <= 4*1024**2, "bounded artifact-only export")
    with TemporaryDirectory(prefix="en03-hakadi-fixed-cutoff-", dir="/private/tmp") as tmp:
        stage = Path(tmp)
        for src, expected in files.items():
            need(src.resolve() == src and src.is_relative_to(WORKSPACE) and ".git" not in src.relative_to(WORKSPACE).parts
                 and digest(src) == expected, "confined pinned artifact")
            dst = stage / src.relative_to(WORKSPACE)
            dst.parent.mkdir(parents=True, exist_ok=True)
            os.link(src, dst)
            need(digest(dst) == expected, "identical staged artifact")
        need(not any(stage.rglob(".git")) and all(p.suffix == ".json" for p in (stage / "storage-density").rglob("*") if p.is_file()),
             "Gitless proof uses storage JSON artifacts only")
        cmd = [python, "-I", "-S", "-B", "-c", WRAPPER, str(WORKSPACE), str(Path(__file__).resolve().relative_to(WORKSPACE)),
               str(path.relative_to(WORKSPACE)), "--producer-receipt-sha256", certificate["producer_receipt_sha256"],
               "--certificate-sha256", digest(path)]
        good = subprocess.run(cmd, cwd=stage, text=True, capture_output=True, timeout=60)
        need(good.returncode == 0, good.stderr)
        rejected = []
        for index, token in ((-3, "pinned producer verifier receipt"), (-1, "pinned joined certificate")):
            altered = cmd.copy()
            altered[index] = "0" * 64
            output = subprocess.run(altered, cwd=stage, text=True, capture_output=True, timeout=30)
            need(output.returncode != 0 and token in output.stderr, "altered pin refused in artifact-only replay")
            rejected.append(token)
    need(not stage.exists() and all(digest(src) == pin for src, pin in files.items()), "stage removed and inputs retained")
    return {"status": "PASS", "exact_replay": True, "gitless": True, "producer_json_only": True,
            "temporary_export_removed": True, "wrong_pin_controls": rejected, "source_files": len(files),
            "denial_probes_per_process": 7, "payload_bytes_copied": 0, "certificate_sha256": digest(path),
            "producer_receipt_sha256": certificate["producer_receipt_sha256"],
            "files_sha256": {str(src.relative_to(WORKSPACE)): pin for src, pin in files.items()},
            "runtime": subprocess.check_output([python, "--version"], text=True).strip()}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("certificate", type=Path)
    cli.add_argument("--producer-receipt-sha256", required=True)
    modes = cli.add_mutually_exclusive_group(required=True)
    modes.add_argument("--capture", action="store_true")
    modes.add_argument("--export-python")
    modes.add_argument("--certificate-sha256")
    args = cli.parse_args()
    computed = build(args.producer_receipt_sha256)
    if args.capture:
        args.certificate.parent.mkdir(parents=True, exist_ok=True)
        with args.certificate.open("xb") as output:
            output.write(encoded(computed))
        print(digest(args.certificate))
    else:
        if args.certificate_sha256:
            need(digest(args.certificate) == args.certificate_sha256, "pinned joined certificate")
        need(args.certificate.read_bytes() == encoded(computed), "byte-identical fixed-cutoff consumer certificate")
        if args.export_python:
            print(encoded(export(computed, args.certificate.resolve(), args.export_python)).decode(), end="")
