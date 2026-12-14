"""Verify whole-string counts and exact cutoff margins from producer artifacts."""

import argparse
from fractions import Fraction as Q
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from solar_hakadi_continuous_request import encoded, request
from verify_no_preview_export import OWNER, WORKSPACE, WRAPPER, digest, need, read

REQUEST = OWNER / "successors/solar-hakadi-continuous-cutoff-v1/request.json"
STORE = WORKSPACE / "storage-density"
PROOFS = {
    "hakadi-continuous-cutoff-v1": (
        "5b011ab75919e98a9421a267ea1615f9199a9ee108e070050d2ca263d921e96c",
        "3274f338dac6abdc68e08899eb88e11f4c2a122017f5766a6e9b0db90c61a930",
    ),
    "hakadi-cutoff-limits-v1": (
        "c8baa73b53f3740736d9b2d7772a7bb7fa9ec5cb1bd92ca42941423ebf70ab94",
        "1aab819a75cf47a2f36df1fbd3d86f073ff2bf1f30494e6aaab5025cfa7d7fb8",
    ),
}


def admitted(name, pins, files):
    receipt = STORE / f"docs/results/2026/12-02/{name[:-3]}-verification.json"
    result = STORE / f"successors/{name}/results/study.json"
    need(tuple(map(digest, (receipt, result))) == pins, "pinned storage producer proof and outcome")
    proof, outcome = read(receipt), read(result)
    audit = proof["independent_audit"]
    need(proof["status"] == audit["status"] == "PASS" and proof["byte_identical_replay"]
         and proof["study_sha256"] == audit["study_sha256"] == pins[1]
         and proof["freeze_sha256"] == outcome["freeze_sha256"], "verified storage producer identity")
    files.update({receipt: pins[0], result: pins[1]})
    return outcome, audit


def verify():
    required = request()
    need(REQUEST.read_bytes() == encoded(required) and required["units"]["work"] == "AC_deliverable_Wh",
         "same upstream TalTech power, stock roles and units")
    files = {WORKSPACE / p: h for p, h in required["source_sha256"].items()}
    for path in (REQUEST, *(OWNER / "tools" / f for f in (
            "verify_no_preview_export.py", "solar_hakadi_continuous_request.py", Path(__file__).name))):
        files[path] = digest(path)
    need(all(digest(p) == h for p, h in files.items()), "unchanged request ancestors")
    (continuous, continuity_audit), (limits, limits_audit) = (admitted(v, pins, files) for v, pins in PROOFS.items())
    need(continuous["request_sha256"] == files[REQUEST]
         and continuity_audit["probes_checked"] == 58
         and limits_audit["work_limits_checked"] == 4
         and limits_audit["unattained_suprema"] == 2, "complete producer audits")
    high = Q(required["cutoff_domain_V"][1])
    power = Q(required["AC_discharge_W"])
    eta = Q(required["discharge_efficiency"])
    radius = Q(1, 40)
    reports = {}
    for rate, record in continuous["rates"].items():
        excluded, included = record["cases"]
        needed, witness = excluded["query"], included["query"]
        need([needed, witness] == [r for r in required["queries"] if r["rate"] == rate]
             and needed["strings"]+1 == witness["strings"]
             and needed["stock_role"] == "necessary" and witness["stock_role"] == "witnessed", "adjacent evaluated counts")
        n = witness["strings"]
        stock = Q(witness["required_AC_Wh"])
        lower = Q(needed["required_AC_Wh"])
        multiplier = eta * 2 * Q(record["reference_shared_current_A"])
        best, reject = included["probes"][0], excluded["probes"][0]
        cutoff = Q(best["cutoff_V"])
        work = list(map(Q, best["guaranteed_stock_band_AC_Wh"]))
        need(best["status"] == "sufficient" and (cutoff-radius)*multiplier*n == power
             and work == [eta*n*Q(x, 10**9) for x in best["minimum_work_nWh"]]
             and work[0] >= stock >= lower, "sufficient stock at first admissible cutoff")
        if reject["status"] == "power_excluded":
            maximum = (high-radius)*multiplier*(n-1)
            need(Q(reject["max_AC_W"]) == maximum < power, "exclusion for every cutoff by power")
            failure = {"reason": "power", "maximum_AC_W": str(maximum)}
        else:
            at = Q(reject["cutoff_V"])
            band = list(map(Q, reject["guaranteed_stock_band_AC_Wh"]))
            need(reject["status"] == "stock_excluded" and (at-radius)*multiplier*(n-1) == power
                 and band == [eta*(n-1)*Q(x, 10**9) for x in reject["minimum_work_nWh"]]
                 and band[1] < lower, "exclusion at the stock-maximizing cutoff")
            failure = {"reason": "stock", "maximum_AC_Wh": list(map(str, band)), "cutoff_V": str(at)}
        limit = limits["rates"][rate]
        tip = Q(limit["nominal_cutoff_V"])
        loss = Q(limit["maximum_common_derating_supremum"])
        left, right = map(Q, included["maximum_common_derating_fraction"])
        need(limit["status"] == "unattained_supremum" and limit["strings"] == n
             and tip+radius == Q(limit["candidate_effective_cutoff_V"])
             and power == (1-loss)*multiplier*n*(tip-radius)
             and left <= loss <= right, "power balance and exact derating within bracket")
        equality, approaching = (list(map(Q, limit[k]["stock_AC_Wh_at_boundary_factor"])) for k in ("equal", "left_limit"))
        for side, values in (("equal", equality), ("left_limit", approaching)):
            need(values == [eta*n*(1-loss)*Q(x, 10**9) for x in limit[side]["terminal_work_nWh"]],
                 "correct conversion of one-sided work")
        need(equality[1] < stock < approaching[0], "derating supremum cannot be attained")
        reports[rate] = {
            "minimum_strings": n, "excluded_smaller_count": failure,
            "stock_maximizing_cutoff_V": str(cutoff),
            "supported_AC_Wh": list(map(str, work)),
            "margin_above_dispatch_witness_AC_Wh": [str(x-stock) for x in work],
            "unattained_common_derating_supremum": str(loss),
            "supremum_cutoff_V": str(tip),
            "AC_Wh_at_supremum": list(map(str, equality)),
            "AC_Wh_approaching_supremum": list(map(str, approaching)),
        }
    return {
        "status": "PASS", "request_sha256": digest(REQUEST), "rates": reports,
        "AC_discharge_W": str(power),
        "files_sha256": {str(p.relative_to(WORKSPACE)): h for p, h in files.items()},
    }


def export_check(result, path, python):
    files = {WORKSPACE / name: h for name, h in result["files_sha256"].items()} | {path: digest(path)}
    need(sum(p.stat().st_size for p in files) < 4*1024**2, "bounded artifact-only staging")
    with TemporaryDirectory(prefix="en03-hakadi-continuum-", dir="/private/tmp") as tmp:
        stage = Path(tmp)
        for src, h in files.items():
            need(src.resolve() == src and src.is_relative_to(WORKSPACE) and digest(src) == h, "confined pinned artifact")
            final = stage / src.relative_to(WORKSPACE)
            final.parent.mkdir(parents=True, exist_ok=True)
            os.link(src, final)
        need(not any(stage.rglob(".git"))
             and not list((stage/"storage-density").rglob("*.py"))
             and not list((stage/"storage-density").rglob("*.gz")), "Gitless consumer data without producer code or samples")
        entry = str(Path(__file__).resolve().relative_to(WORKSPACE))
        cmd = [python, "-I", "-S", "-B", "-c", WRAPPER, str(WORKSPACE), entry, str(path.relative_to(WORKSPACE)),
               "--receipt-sha256", digest(path)]
        got = subprocess.run(cmd, cwd=stage, text=True, capture_output=True, timeout=30)
        need(got.returncode == 0, got.stderr)
        cmd[-1] = "0"*64
        bad = subprocess.run(cmd, cwd=stage, text=True, capture_output=True, timeout=30)
        need(bad.returncode != 0 and "pinned receipt" in bad.stderr, "incorrect receipt pin rejected")
    need(not stage.exists() and all(digest(p) == h for p, h in files.items()), "stage removed and inputs retained")
    print(f"PASS artifact-only replay of {len(files)} files and a wrong receipt pin refusal")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("path", type=Path)
    group = cli.add_mutually_exclusive_group(required=True)
    group.add_argument("--capture", action="store_true")
    group.add_argument("--receipt-sha256")
    group.add_argument("--export-python")
    args = cli.parse_args()
    outcome = verify()
    if args.capture:
        with args.path.open("xb") as writer:
            writer.write(encoded(outcome))
    else:
        if args.receipt_sha256:
            need(digest(args.path) == args.receipt_sha256, "pinned receipt")
        need(args.path.read_bytes() == encoded(outcome), "byte-identical joined certificate")
        if args.export_python:
            export_check(outcome, args.path.resolve(), args.export_python)
