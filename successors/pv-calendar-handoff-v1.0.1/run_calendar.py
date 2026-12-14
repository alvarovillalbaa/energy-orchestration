"""Freeze and replay the calendar-local midnight-retention frontier."""

import argparse
from datetime import date
from fractions import Fraction as Q
from pathlib import Path
import sys

from handoff import Day, inverse

HERE = Path(__file__).resolve().parent
FULL = HERE.with_name("pv-midnight-retention-v1") / "full-retention-v1"
sys.path.insert(0, str(FULL))
import run_full as predecessor
from run_full import claim, digest, encode, need, read
from retention import condition

retained = predecessor.parent
OWNER = retained.OWNER
RECEIPT = OWNER / "docs/results/2026/11-27/pv-midnight-retention-verification.json"
METHOD = ("README.md", "protocol.json", "handoff.py", "run_calendar.py",
          "audit_calendar.py", "tests/test_handoff.py", "deviation.json")
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"


def bind(independent=False):
    plan = read(HERE / "protocol.json")
    failed = HERE.with_name("pv-calendar-handoff-v1")
    deviation = read(HERE / "deviation.json")
    for suffix, key in (("freeze.json", "predecessor_freeze_sha256"),
                        ("results/first-attempt.json", "predecessor_attempt_sha256"),
                        ("results/first-attempt-failure.json", "predecessor_failure_sha256")):
        need(digest(failed / suffix) == deviation[key], "preserved first failed attempt")
    need(deviation["successor"] == plan["study"], "corrected runner identity")
    pin = plan["parent_receipt_sha256"]
    need(digest(RECEIPT) == pin, "pinned midnight evidence")
    receipt = read(RECEIPT)
    need(receipt["status"] == "PASS", "accepted full-retention lineage")
    files = receipt["files_sha256"]
    for name, expected in files.items():
        need(digest(OWNER / name) == expected, f"unchanged parent {name}")
    full, base, old, scope, source, obligations, notes, reader, _, meta = predecessor.bind(independent=independent)
    need(receipt["studies"] == [base["study"], full["study"]]
         and plan["converter_W"] in scope["gates_W"] and plan["summary"] in scope["summaries"]
         and plan["standby_W"] in base["standby_W"], "matched original delivery domain")
    prefix = str(FULL.relative_to(OWNER))
    stamp = predecessor.admit(full, meta, files[prefix + "/freeze.json"])
    accepted = predecessor.recorded(stamp, files[prefix + "/results/study.json"])
    freeze = {"study": plan["study"], "before_first_calendar_support": True,
              "parent_receipt_sha256": pin, "files_sha256": {name: digest(HERE / name) for name in METHOD}}
    return plan, old, source, obligations, notes, reader, receipt, accepted, freeze


def admit(freeze, pin):
    need(digest(FREEZE) == pin and read(FREEZE) == freeze, "externally pinned calendar method")
    return {"study": freeze["study"], "freeze_sha256": pin, "exclusive_first_capture": True}


def recorded(marker, pin):
    path = OUT / "study.json"
    need(read(OUT / "first-attempt.json") == marker, "original calendar attempt")
    need(digest(path) == pin, "externally pinned calendar outcome")
    return read(path)


def graph_by_radius(dates):
    order = [date.fromisoformat(d).toordinal() for d in dates]
    distances = [[abs(a - b) for b in order] for a in order]
    for radius in range(order[-1] - order[0] + 1):
        yield radius, tuple(tuple(i for i, delta in enumerate(row) if delta <= radius) for row in distances)


def persists(days, incoming, result):
    if result["threshold"] is None:
        return True
    r = result["threshold"][1]
    x = result["opening_invariant_Wh"]
    after = [r * min(d.closing, d.gain + v) for d, v in zip(days, x, strict=True)]
    return all(min(after[i] for i in previous) >= x[j] for j, previous in enumerate(incoming))


def chronological(metrics, days, runs, capacity, conversion, rounds):
    def openings(r):
        if r == 0:
            return predecessor.zero_openings(metrics, runs, capacity, repeated=False)
        return condition(metrics, runs, capacity, r, repeated=False)[1]

    high = Q(1)
    attained = openings(high)
    if attained is None:
        return {"threshold": None}
    ratio, source = max(((days[j + 1].opening / days[j].closing, j)
                         for a, b in runs for j in range(a, b - 1)
                         if days[j].closing > 0), default=(Q(0), None))
    low = ratio
    at_floor = openings(low)
    if at_floor is not None:
        return {"threshold": [low, low], "opening_Wh_by_run": [x / conversion for x in at_floor],
                "exact_edge_source": source}
    for _ in range(rounds):
        probe = (low + high) / 2
        accepted = openings(probe)
        if accepted is None:
            low = probe
        else:
            high, attained = probe, accepted
    return {"threshold": [low, high], "opening_Wh_by_run": [x / conversion for x in attained]}


def calculate(plan, old, source, obligations, notes, receipt, accepted, pin):
    dates, runs, spans, unit, capacity = retained.coordinates(source, notes, old)
    wh = unit * (3600 // source[3].seconds)
    gate, arm, aux = (plan["converter_W"], plan["summary"], plan["standby_W"])
    need(len(dates) == receipt["source"]["admitted_dates"]
         and len(notes["excluded"]) == receipt["source"]["excluded_dates"], "same admitted and omitted days")
    tape = retained.blocks(source, gate, arm, obligations)
    need(all(d <= int(gate) * unit for block in tape for _, d, _ in block), "same converted power limit")
    cases = {}
    rounds = plan["retention_bisections"]
    previous = accepted["minimum_retention"][gate][arm][aux]
    graphs = list(graph_by_radius(dates))
    for label in plan["efficiencies"]:
        metrics = retained.daily(tape, spans, Q(label), Q(aux), unit)
        need(all(draw.value >= -capacity for _, _, _, draw in metrics), "full stock covers every within-day draw")
        days = [Day(-prefix.value / wh, gain.value / wh, (capacity + suffix.value) / wh)
                for gain, prefix, suffix, _ in metrics]
        need(all(0 <= row.opening <= Q(capacity, wh) and 0 <= row.closing <= Q(capacity, wh)
                 and row.closing <= Q(capacity, wh) + row.gain for row in days), "admissible daily stock map")

        frontier = {}
        result = None
        for radius, incoming in graphs:
            if result is None or not persists(days, incoming, result):
                result = inverse(days, incoming, rounds)
            frontier[str(radius)] = result
        observed = chronological(metrics, days, runs, capacity, wh, rounds)
        unrestricted = frontier[str(graphs[-1][0])]["threshold"]
        if label in previous["any_order"]:
            old_any = previous["any_order"][label]
            need(unrestricted == (None if old_any is None else list(map(Q, old_any["bracket"]))),
                 "exact unrestricted predecessor parity")
        if label == "0.90":
            r = Q(receipt["primary"]["boundary_at_90_percent_conversion"]["exact_chronological_retention"])
            need(observed["threshold"] == [r, r], "exact chronological predecessor parity")
        cases[label] = {"daily_maps_Wh": days, "chronological": observed, "by_calendar_radius_days": frontier}
    return {"study": plan["study"], "freeze_sha256": pin, "dates": dates, "observed_runs": notes["runs"],
            "excluded_dates": notes["excluded"], "capacity_Wh": Q(capacity, wh),
            "maximum_radius_days": graphs[-1][0], "by_efficiency": cases}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("seal", "capture", "replay"))
    parser.add_argument("--freeze-sha256")
    parser.add_argument("--study-sha256")
    args = parser.parse_args()
    plan, old, source, obligations, notes, _, receipt, accepted, freeze = bind()
    if args.action == "seal":
        need(not OUT.exists(), "fresh calendar-support version")
        claim(FREEZE, freeze)
        print(digest(FREEZE))
        return
    marker = admit(freeze, args.freeze_sha256)
    if args.action == "capture":
        OUT.mkdir()
        claim(OUT / "first-attempt.json", marker)
    else:
        recorded(marker, args.study_sha256)
    outcome = calculate(plan, old, source, obligations, notes, receipt, accepted, args.freeze_sha256)
    path = OUT / "study.json"
    if args.action == "capture":
        claim(path, outcome)
    else:
        need(path.read_bytes() == encode(outcome), "byte-identical calendar policy replay")
    print(digest(path))


if __name__ == "__main__":
    main()
