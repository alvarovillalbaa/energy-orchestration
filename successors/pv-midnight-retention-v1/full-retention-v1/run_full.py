"""Find minimum midnight retention throughout the unit interval."""

import argparse
from fractions import Fraction as Q
from functools import cache
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import run_retention as parent
from run_retention import claim, digest, encode, need, read
from retention import condition

METHOD = ("README.md", "protocol.json", "run_full.py", "audit_full.py", "tests/test_full.py")
FREEZE = HERE / "freeze.json"
ATTEMPT = HERE / "results/first-attempt.json"
STUDY = HERE / "results/study.json"


def bind(independent=False):
    plan = read(HERE / "protocol.json")
    base, old, scope, source, obligations, notes, reader, ancestor, metadata = parent.bind(independent=independent)
    mark = parent.admit(base, metadata, plan["parent_freeze_sha256"])
    prior = parent.recorded(mark, plan["parent_study_sha256"])
    freeze = {"study": plan["study"], "before_first_full_retention": True,
              "files_sha256": {name: digest(HERE / name) for name in METHOD}}
    return plan, base, old, scope, source, obligations, notes, reader, prior, freeze


def zero_openings(days, runs, cap, repeated):
    if any(draw.value < -cap for _, _, _, draw in days):
        return None
    initials = [a for a, _ in runs]
    for i, row in enumerate(days):
        if (repeated or i not in initials) and row[1].value < 0:
            return None
    return [Q(0)] if repeated else [-days[a][1].value for a in initials]


def solve(days, runs, capacity, prior, rounds, repeated):
    if prior is None:
        return None
    lower, upper = map(Q, prior)
    regime = "inherited"
    if lower == upper == Q(1, 2):
        if (reserves := zero_openings(days, runs, capacity, repeated)) is not None:
            return {"bracket": [Q(0), Q(0)], "opening_units": reserves, "limiting_condition": "zero_feasible"}
        lower = Q(0)
        regime = "lower_half"
        if repeated:
            a = -min(row[1].value for row in days)
            b = -min(row[2].value for row in days)
            g = min(row[0].value for row in days)
            upper = max(a / (capacity - b), a / (a + g))
            lower = upper
        else:
            for _ in range(rounds):
                mid = (lower + upper) / 2
                if condition(days, runs, capacity, mid, False)[0] is None:
                    upper = mid
                else:
                    lower = mid
    failure, reserves = condition(days, runs, capacity, upper, repeated)
    need(failure is None and reserves is not None, "known feasible full-domain retention")
    if repeated:
        a = -min(row[1].value for row in days)
        b = -min(row[2].value for row in days)
        g = min(row[0].value for row in days)
        active = []
        if upper * (capacity - b) == a:
            active.append("capacity_handoff")
        if upper * (a + g) == a:
            active.append("replenishment")
        need(active and upper == lower, "at least one exact invariant boundary")
        regime = active
    return {"bracket": [lower, upper], "opening_units": reserves, "limiting_condition": regime}


def calculate(plan, base, old, scope, source, obligations, notes, prior, pin):
    _, runs, spans, unit, capacity = parent.coordinates(source, notes, old)
    wh = (3600 // source[3].seconds) * unit
    values = {}
    for gate in scope["gates_W"]:
        values[gate] = {}
        for arm in scope["summaries"]:
            tape = parent.blocks(source, gate, arm, obligations)
            values[gate][arm] = {}
            for s in base["standby_W"]:
                standby = Q(s)

                @cache
                def metrics(eta):
                    return parent.daily(tape, spans, eta, standby, unit)

                card = {}
                for order in ("chronological", "any_order"):
                    rows = {}
                    for e, old_bracket in prior["frontiers"][gate][arm]["by_standby_W"][s][order]["by_efficiency"].items():
                        answer = None if old_bracket is None else solve(
                            metrics(Q(e)), runs, capacity, old_bracket, plan["lower_half_observed_bisections"],
                            repeated=order == "any_order",
                        )
                        if answer is not None:
                            answer["opening_Wh"] = [v / wh for v in answer.pop("opening_units")]
                        rows[e] = answer
                    card[order] = rows
                values[gate][arm][s] = card
    return {"study": plan["study"], "freeze_sha256": pin, "retention_interval": plan["retention_interval"],
            "minimum_retention": values}


def admit(plan, freeze, pin):
    need(digest(FREEZE) == pin and read(FREEZE) == freeze, "pinned full retention method")
    return {"study": plan["study"], "freeze_sha256": pin, "exclusive_first_capture": True}


def recorded(marker, pin):
    need(read(ATTEMPT) == marker, "full retention first attempt")
    need(digest(STUDY) == pin, "pinned full retention study")
    return read(STUDY)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "capture", "replay"))
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    plan, base, old, scope, source, obligations, notes, _, prior, freeze = bind()
    if args.action == "seal":
        need(not ATTEMPT.exists(), "unattempted domain extension")
        claim(FREEZE, freeze)
        print(digest(FREEZE))
        return
    marker = admit(plan, freeze, args.freeze_sha256)
    if args.action == "capture":
        ATTEMPT.parent.mkdir()
        claim(ATTEMPT, marker)
        claim(STUDY, calculate(plan, base, old, scope, source, obligations, notes, prior, args.freeze_sha256))
    else:
        recorded(marker, args.study_sha256)
        need(STUDY.read_bytes() == encode(calculate(plan, base, old, scope, source, obligations, notes, prior, args.freeze_sha256)),
             "byte-identical full retention replay")
    print(digest(STUDY))


if __name__ == "__main__":
    main()
