"""Replay the source-bound minimum total import comparison."""

import argparse
from fractions import Fraction as Q
from itertools import pairwise
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("thermal-pv-grid-charge-energy-v1")
RECEIPT = OWNER / "docs/results/2026/11-28/thermal-pv-grid-charge-energy-verification.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
METHOD = ("README.md", "protocol.json", "dispatch_import.py", "run_total_import.py", "audit_total_import.py",
          "tests/test_import.py")

sys.path.insert(0, str(PARENT))
import run_budget as previous
from run_budget import ARMS, CAPS, Tape, arguments, claim, digest, encode, need, profiles, read, span
from dispatch_import import evaluate


def bind(thermal_root, solar_root):
    plan = read(HERE / "protocol.json")
    need(digest(RECEIPT) == plan["parent_receipt_sha256"], "pinned grid-first objective receipt")
    proof = read(RECEIPT)
    need(proof["status"] == "PASS" and
         all(digest(OWNER / p) == h for p, h in proof["files_sha256"].items()), "unchanged accepted grid-first artifacts")
    bound, prior_freeze = previous.bind(thermal_root, solar_root)
    mark = previous.admit(prior_freeze, proof["freeze_sha256"])
    archived = previous.recorded(mark, proof["study_sha256"])
    need(tuple(plan["caps"]) == CAPS and plan["site_paths"] == len(archived["rows"]) * len(ARMS) == 675
         and plan["clock_seconds"] == 10, "same thermal paths and path-specific caps")
    freeze = {"study": plan["study"], "parent_receipt_sha256": plan["parent_receipt_sha256"],
              "parent_study_sha256": proof["study_sha256"],
              "files_sha256": {p: digest(HERE / p) for p in METHOD}}
    return (plan, bound, archived), freeze


def paths(context, reader):
    _, bound, archived = context
    for (dates, tag, quarters, loads, limits), old in zip(previous.cases(bound, reader), archived["rows"], strict=True):
        need(list(dates) == old["dates"] and tag == old["forcing"], "same frozen date and scenario pairing")
        for arm in ARMS:
            for name in CAPS:
                need(limits[arm][name] == Q(old["arms"][arm][name]["cap_kW"]), "same three cap values")
        yield dates, tag, quarters, loads, limits, old["arms"]


def summarize(rows, original):
    cohort = [r["arms"][arm] for r in rows for arm in ARMS]
    former = [r["arms"][arm] for r in original for arm in ARMS]
    outcomes = {}
    for name in CAPS:
        measure = lambda p: Q(p[name]["minimum_total_import_AC_kWh"])
        import_min = [measure(c) for c in cohort]
        savings = [Q(p[name]["total_grid_AC_kWh"]) - q for p, q in zip(former, import_min, strict=True)]
        delta = [measure(c) - Q(c[CAPS[0]]["minimum_total_import_AC_kWh"]) for c in cohort]
        prior_delta = [Q(p[name]["total_grid_AC_kWh"]) - Q(p[CAPS[0]]["total_grid_AC_kWh"]) for p in former]
        paid = [Q(c[name]["attaining_grid_charge_AC_kWh"]) for c in cohort]
        paid_premium = [u - Q(p[name]["minimum_grid_charge_AC_kWh"]) for u, p in zip(paid, former, strict=True)]
        outcomes[name] = {
            "minimum_total_import_AC_kWh": span(import_min),
            "matched_cap_reduction_from_grid_first_AC_kWh": span(savings),
            "strictly_lower_than_grid_first": sum(x > 0 for x in savings),
            "change_from_assisted_minimum_AC_kWh": span(delta),
            "paths_lower_than_assisted_minimum": sum(x < 0 for x in delta),
            "paths_higher_than_assisted_minimum": sum(x > 0 for x in delta),
            "grid_first_paths_higher_than_assisted_minimum": sum(x > 0 for x in prior_delta),
            "attaining_grid_charge_AC_kWh": span(paid),
            "attaining_grid_charge_premium_AC_kWh": span(paid_premium),
            "paid_premium_paths": sum(x > 0 for x in paid_premium),
        }
    return outcomes


def execute(context, marker):
    plan, bound, archived = context
    plant = bound[0][0]
    result = []
    for dates, tag, quarters, loads, limits, old in paths(context, profiles):
        arms = {}
        for name in ARMS:
            tape = Tape(quarters, loads[name], plant)
            arms[name] = {label: evaluate(tape, cap, plant) for label, cap in limits[name].items()}
            for previous_cap, cap in pairwise(arms[name].values()):
                need(previous_cap["minimum_total_import_AC_kWh"] >= cap["minimum_total_import_AC_kWh"],
                     "minimum cannot rise as the cap relaxes")
            for label, card in arms[name].items():
                need(card["minimum_total_import_AC_kWh"] <= Q(old[name][label]["total_grid_AC_kWh"])
                     and card["attaining_grid_charge_AC_kWh"] >= Q(old[name][label]["minimum_grid_charge_AC_kWh"])
                     and card["minimum_required_opening_kWh"] == Q(old[name][label]["minimum_required_opening_kWh"]),
                     "retained grid-first witness and paid-energy lower bound")
        result.append({"dates": dates, "forcing": tag, "arms": arms})
    need(len(result) * len(ARMS) == plan["site_paths"], "all source paths")
    return marker | {"status": "PASS", "source_counts": archived["source_counts"], "rows": result,
                     "summary": summarize(result, archived["rows"])}


def admission(freeze, pin):
    need(digest(FREEZE) == pin and read(FREEZE) == freeze, "externally pinned import method")
    return {"study": freeze["study"], "freeze_sha256": pin, "exclusive_first_capture": True}


def recorded(marker, pin):
    path = OUT / "study.json"
    need(read(OUT / "first-attempt.json") == marker and digest(path) == pin, "externally pinned total import capture")
    return read(path)


def cli(actions=False):
    parser = argparse.ArgumentParser(description=__doc__)
    arguments(parser)
    if actions:
        parser.add_argument("action", choices=("seal", "capture", "replay"))
    parser.add_argument("--freeze-sha256", required=not actions)
    parser.add_argument("--study-sha256", required=not actions)
    return parser.parse_args()


if __name__ == "__main__":
    args = cli(True)
    context, freeze = bind(args.thermal_root, args.solar_root)
    if args.action == "seal":
        need(not OUT.exists(), "fresh total-import trial")
        claim(FREEZE, freeze)
        print(digest(FREEZE))
    else:
        marker = admission(freeze, args.freeze_sha256)
        if args.action == "capture":
            OUT.mkdir()
            claim(OUT / "first-attempt.json", marker)
            claim(OUT / "study.json", execute(context, marker))
        else:
            saved = recorded(marker, args.study_sha256)
            need(encode(saved) == encode(execute(context, marker)), "byte-identical total import replay")
        print(digest(OUT / "study.json"))
