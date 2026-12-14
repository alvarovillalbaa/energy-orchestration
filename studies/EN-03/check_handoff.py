"""Independently reconstruct the published EN-03 intervals without the two original archives."""

from fractions import Fraction as Q
import hashlib
from itertools import pairwise, product
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
STAGE = ROOT / "successors/solar-hakadi-retimed-clock-v1.0.1"
REPORT = ROOT / "docs/results/2026/12-13/solar-hakadi-retimed-clock-verification.json"


def confirmed(condition):
    if not condition:
        raise ValueError("unverified dispatch transfer")


def inspect(study):
    caps = [Q("4.06035"), Q("4.0760")]
    fractions = [Q(i, 4) for i in range(1, 5)]
    confirmed([Q(x) for x in study["cap_V_interval"]] == caps)
    confirmed((study["count"], study["reserve_W"], study["opening_allowance_mAh"]) == (83, 1, 149))
    confirmed(Q(study["dispatch_stock_AC_requirement_Wh"]) == Q(814529999, 15000000))
    confirmed(Q(study["reserve_target_pack_W"]) == Q(809290368017, 798000000) * Q("0.90") + 1)
    rows = study["cases"]
    confirmed([(Q(r["cap_V"]), Q(r["shared_fraction"])) for r in rows] == list(product(caps, fractions)))
    bounds = {}
    anchor = Q(study["fixed_pair_radius_bracket_ms"][0])
    for row in rows:
        key = Q(row["cap_V"]), Q(row["shared_fraction"])
        low, high = map(Q, row["radius_bracket_ms"])
        confirmed(low < high)
        confirmed(row["status"] == ("unresolved" if key[1] == Q("1/4") else "adjacent"))
        confirmed((high - low == Q(".01")) == (row["status"] == "adjacent"))
        bounds[key] = low, high

    def bracket(lower, upper):
        low = max([anchor] + [v[0] for k, v in bounds.items() if all(a <= b for a, b in zip(k, lower))])
        high = min(v[1] for k, v in bounds.items() if all(a >= b for a, b in zip(k, upper)))
        confirmed(low < high)
        return low, high

    for r in rows:
        key = Q(r["cap_V"]), Q(r["shared_fraction"])
        confirmed(tuple(map(Q, r["monotone_radius_bracket_ms"])) == bracket(key, key))
    bands = study["continuous_fraction_and_cap_bands"]
    confirmed(len(bands) == 3)
    for (a, b), band in zip(pairwise(fractions), bands):
        confirmed(tuple(map(Q, band["shared_fraction_interval"])) == (a, b))
        confirmed(tuple(map(Q, band["radius_bracket_ms"])) == bracket((caps[0], a), (caps[1], b)))


if __name__ == "__main__":
    proof = json.loads(REPORT.read_bytes())
    for name in ("results/study.json", "results/first-attempt.json", "freeze.json",
                 "run_retimed_clock_join.py", "README.md", "protocol.json"):
        source = STAGE / name
        confirmed(hashlib.sha256(source.read_bytes()).hexdigest() ==
                  proof["files_sha256"]["energy-orchestration/" + str(source.relative_to(ROOT))])
    study = json.loads((STAGE / "results/study.json").read_bytes())
    confirmed(proof["study_sha256"] == "14e381516f37bdd9b33cd5dcf5c423e2264af7896e9d468bcd74f723005ad8b7" and
              hashlib.sha256((STAGE / "results/study.json").read_bytes()).hexdigest() == proof["study_sha256"])
    inspect(study)
    study["cases"][0]["status"] = "adjacent"
    try:
        inspect(study)
    except ValueError:
        print("PASS 8 rows, 3 bands, direct 25% unresolved, status tamper rejected")
    else:
        raise ValueError("accepted altered direct-search status")
