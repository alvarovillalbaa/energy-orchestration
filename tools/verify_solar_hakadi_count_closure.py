"""Join the audited dispatch bounds and integer thresholds without reoptimizing either."""

from fractions import Fraction as Q
from pathlib import Path

from verify_no_preview_export import OWNER, WORKSPACE, digest, need, read

COUNT = OWNER/"successors/solar-hakadi-string-count-v1/results/study.json"
COUNT_RECEIPT = OWNER/"docs/results/2026/12-02/solar-hakadi-string-count-verification.json"
SOLAR = WORKSPACE/"solar-capture/successors/pv-slew-hakadi-threshold-v1.1/results/study.json"
SOLAR_RECEIPT = WORKSPACE/"solar-capture/docs/results/2026/12-02/pv-slew-hakadi-threshold-verification.json"


def admitted(study, receipt, pin):
    need(digest(receipt) == pin, "pinned source verification")
    proof, result = read(receipt), read(study)
    audit = proof["independent_audit"]
    need(proof["status"] == audit["status"] == "PASS" and proof["byte_identical_replay"]
         and proof["study_sha256"] == audit["study_sha256"] == digest(study)
         and proof["freeze_sha256"] == result["freeze_sha256"], "verified source result")
    return result, audit


def verify():
    count, audit_count = admitted(COUNT, COUNT_RECEIPT, "074c2eb17594064342eeb0cb7684c4eeec0235ecd7d7d315875fbd52230dbc22")
    solar, audit_solar = admitted(SOLAR, SOLAR_RECEIPT, "e649af3040c4105976e5435fd9f004071f0a646185c91e0b463895a814d4449c")
    lo, hi = map(Q, solar["minimum_capacity_Wh"])
    need(audit_count["integer_minima_checked"] == 4032 and audit_solar["runs_checked"] == solar["runs"] == 100
         and audit_solar["minimum_capacity_Wh"] == solar["minimum_capacity_Wh"]
         and audit_solar["targets_met"] == ["2", "1"]
         and solar["study"] == "en01/pv-slew-hakadi-threshold/1.1.0"
         and count["study"] == "en03/solar-hakadi-string-count/1.0.0"
         and solar["stock_boundary"] == "AC_deliverable"
         and count["units"]["capacity"] == "AC_deliverable_Wh"
         and Q(solar["AC_converter_W"]) == Q(count["AC_discharge_W"]) == 1015
         and Q(count["discharge_efficiency"])**2 == Q(solar["round_trip_efficiency"])
         and lo == Q(count["AC_deliverable_cases_Wh"]["rescheduled_lower"])
         and lo <= hi < Q(count["AC_deliverable_cases_Wh"]["rescheduled_witness"])
         and Q(solar["maximum_run_shortfall_Wh"]) <= Q("0.001"), "same cohort, units and terminal boundary")
    evidence = {}
    for target in solar["targets"]:
        rate, n = target["rate"], target["strings"]
        rows = count["rates"][rate]["stock_thresholds_by_string_count"]
        options = {r[0]: r[1:] for r in rows}
        cutoff, supported, possible = options[n]
        supported, possible = Q(supported), Q(possible)
        need(target["dispatch_witness_meets_threshold"] and cutoff == target["power_admissible_cutoff_mV"]
             and [supported, possible] == list(map(Q, target["stock_threshold_Wh"]))
             and hi <= supported and n == count["rates"][rate]["cases"]["rescheduled_lower"]["minimum_strings"][0],
             "constructive count with the refined export schedule")
        below = Q(options[n-1][2]) if n-1 in options else None
        need((below is None and n == rows[0][0]) or (below is not None and below < lo),
             "one fewer string excluded by rated power or necessary PV stock")
        evidence[rate] = {"minimum_strings": n, "witness_cutoff_mV": cutoff,
                          "certified_work_margin_Wh": str(supported-hi),
                          "next_smaller_string_count_excluded_by": "power" if below is None else "stock",
                          "next_smaller_maximum_possible_stock_Wh": None if below is None else str(below)}
    need(set(evidence) == {"1", "2"}, "both rate-labeled cases")
    files = [COUNT, COUNT_RECEIPT, SOLAR, SOLAR_RECEIPT, Path(__file__).resolve()]
    return {"status": "PASS", "deliverable_stock_interval_Wh": [str(lo), str(hi)],
            "rates": evidence, "files_sha256": {str(p.relative_to(WORKSPACE)): digest(p) for p in files}}


if __name__ == "__main__":
    import json
    print(json.dumps(verify(), sort_keys=True, indent=2))
