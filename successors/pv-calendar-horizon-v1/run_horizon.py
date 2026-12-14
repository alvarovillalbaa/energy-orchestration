"""Freeze and replay the finite-horizon calendar support comparison."""

import argparse
from datetime import date
from fractions import Fraction as Q
from hashlib import file_digest
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
WORKSPACE = OWNER.parent
PARENT = HERE.with_name("pv-calendar-handoff-v1.0.1")
RECEIPT = OWNER / "docs/results/2026/11-27/pv-calendar-handoff-verification.json"
SOLAR = WORKSPACE / "solar-capture"
PRODUCER_RECEIPT = SOLAR / "docs/results/2026/11-25/pv-ten-second-ramps-verification.json"
PROJECTION = SOLAR / "successors/pv-ten-second-ramps-v1/power.csv.gz"
METHOD = ("README.md", "protocol.json", "horizon.py", "run_horizon.py", "audit_horizon.py",
          "tests/test_horizon.py")
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"


def need(valid, explanation):
    if not valid:
        raise ValueError(explanation)


def digest(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def encode(record):
    return (json.dumps(record, sort_keys=True, separators=(",", ":"), default=str, allow_nan=False) + "\n").encode()


def claim(path, record):
    with path.open("xb") as stream:
        stream.write(encode(record))


def bind():
    plan = read(HERE / "protocol.json")
    need(digest(RECEIPT) == plan["calendar_receipt_sha256"], "pinned calendar receipt")
    need(digest(PRODUCER_RECEIPT) == plan["producer_receipt_sha256"], "pinned EN-01 producer receipt")
    parent, producer = read(RECEIPT), read(PRODUCER_RECEIPT)
    need(parent["status"] == producer["status"] == "PASS" and all(
        digest(OWNER / p) == h for p, h in parent["files_sha256"].items()), "accepted parent evidence")
    need(plan["producer_projection_sha256"] == producer["projection_sha256"]
         == parent["source"]["producer_projection_sha256"] == digest(PROJECTION)
         and PROJECTION.stat().st_size == producer["projection_bytes"], "matched EN-01 raw projection")
    parent_freeze = read(PARENT / "freeze.json")
    need(all(digest(PARENT / p) == h for p, h in parent_freeze["files_sha256"].items()),
         "unchanged parent method")
    path = PARENT / "results/study.json"
    inherited = read(path)
    need(parent["study"] == inherited["study"] and parent["freeze_sha256"] == inherited["freeze_sha256"]
         == digest(PARENT / "freeze.json")
         and inherited["maximum_radius_days"] == plan["calendar_radius_endpoints_days"][1]
         and len(inherited["dates"]) == parent["source"]["admitted_days"] == 56,
         "unchanged audited calendar profiles")
    freeze = {
        "study": plan["study"], "calendar_receipt_sha256": plan["calendar_receipt_sha256"],
        "calendar_study_sha256": digest(path), "producer_receipt_sha256": plan["producer_receipt_sha256"],
        "producer_projection_sha256": plan["producer_projection_sha256"],
        "files_sha256": {name: digest(HERE / name) for name in METHOD},
    }
    return plan, inherited, freeze


def admit(freeze, pin):
    need(digest(FREEZE) == pin and read(FREEZE) == freeze, "externally pinned horizon method")
    return {"study": freeze["study"], "freeze_sha256": pin, "exclusive_first_capture": True}


def recorded(marker, pin):
    need(read(OUT / "first-attempt.json") == marker, "original horizon capture")
    path = OUT / "study.json"
    need(digest(path) == pin, "externally pinned horizon outcome")
    return read(path)


def calculate(plan, inherited, pin):
    from horizon import shortest, supports

    dates = inherited["dates"]
    ordinals = [date.fromisoformat(d).toordinal() for d in dates]
    need(ordinals == sorted(set(ordinals)), "strict date order")
    maximum = plan["max_operating_days"]
    capacity = Q(inherited["capacity_Wh"])
    lo, hi = plan["calendar_radius_endpoints_days"]
    radii = range(lo, hi + 1)
    graphs = {r: supports(ordinals, r) for r in radii}
    cases = {}
    for eta in plan["efficiencies"]:
        source = inherited["by_efficiency"][eta]
        maps = [tuple(map(Q, row)) for row in source["daily_maps_Wh"]]
        need(len(maps) == len(dates) and all(0 <= a <= capacity and 0 <= c <= capacity
                                          and c <= capacity + g for a, g, c in maps),
             "complete physical stock map roster")
        rates = {}
        for text in plan["retentions"]:
            r = Q(text)
            need(0 < r <= 1, "physical retention fraction")
            cards = {}
            failure_days = []
            for radius in radii:
                old = source["by_calendar_radius_days"][str(radius)]
                interval = old["threshold"]
                if interval is not None and Q(interval[1]) <= r:
                    card = {"status": "indefinite", "parent_invariant_retention": interval[1]}
                else:
                    card = shortest(maps, capacity, r, graphs[radius], maximum)
                cards[str(radius)] = card
                failure_days.append(card.get("first_failure_day", maximum + 1))
            need(failure_days == sorted(failure_days, reverse=True), "nested calendar-radius supports")
            rates[text] = {
                "radii": cards,
                "first_radius_missing_horizon": {
                    str(n): next((radius for radius, day in zip(radii, failure_days, strict=True) if day <= n), None)
                    for n in plan["planning_horizons_days"]
                },
            }
        cases[eta] = rates
    return {"study": plan["study"], "freeze_sha256": pin, "profile_dates": dates,
            "max_operating_days": maximum, "by_efficiency": cases}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("seal", "capture", "replay"))
    parser.add_argument("--freeze-sha256")
    parser.add_argument("--study-sha256")
    args = parser.parse_args()
    plan, inherited, freeze = bind()
    if args.action == "seal":
        need(not OUT.exists(), "fresh calendar horizon")
        claim(FREEZE, freeze)
        print(digest(FREEZE))
        return
    marker = admit(freeze, args.freeze_sha256)
    if args.action == "capture":
        OUT.mkdir()
        claim(OUT / "first-attempt.json", marker)
    else:
        recorded(marker, args.study_sha256)
    result = calculate(plan, inherited, args.freeze_sha256)
    path = OUT / "study.json"
    if args.action == "capture":
        claim(path, result)
    else:
        need(path.read_bytes() == encode(result), "byte-identical finite-horizon replay")
    print(digest(path))


if __name__ == "__main__":
    main()
