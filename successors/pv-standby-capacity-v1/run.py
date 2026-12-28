"""Seal and solve capacity–delivery tradeoffs for the frozen standby scenarios."""

import argparse
from fractions import Fraction as Q
from functools import cache
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import sys

from capacity import Day, sizing, target_supported


HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
WORKSPACE = OWNER.parent
FREEZE = HERE / "freeze.json"
ATTEMPT = HERE / "results/first-attempt.json"
STUDY = HERE / "results/study.json"
METHOD = ("README.md", "protocol.json", "source-lock.json", "capacity.py", "run.py", "audit.py",
          "tests/test_capacity.py")


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def encode(record):
    return (json.dumps(record, default=str, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode()


def claim(path, record):
    with path.open("xb") as stream:
        stream.write(encode(record))


def bind_lock(plan):
    locked = read(HERE / "source-lock.json")
    receipt_name = str(Path(OWNER.name) / plan["parent_receipt"])
    need(locked[receipt_name] == plan["parent_receipt_sha256"], "parent receipt pin")
    for name, pin in locked.items():
        file = (WORKSPACE / name).resolve()
        need(file.is_relative_to(WORKSPACE) and digest(file) == pin, f"input pin {name}")
    return locked


def freeze_record(plan):
    return {"study": plan["study"], "before_first_capacity_evaluation": True,
            "files_sha256": {name: digest(HERE / name) for name in METHOD},
            "source_lock_sha256": digest(HERE / "source-lock.json"), "input_file_count": len(bind_lock(plan))}


def verify(plan, freeze_pin):
    need(digest(FREEZE) == freeze_pin, "freeze pin")
    need(read(FREEZE) == freeze_record(plan), "frozen method and source lock")


def admitted(plan, independent=False):
    parent = HERE.with_name(plan["parent_successor"])
    sys.path.insert(0, str(parent))
    try:
        import run_standby as producer
        if independent:
            import audit_standby as verifier
        else:
            verifier = None
    finally:
        sys.path.pop(0)
    receipt = read(OWNER / plan["parent_receipt"])
    need(receipt["status"] == "PASS" and receipt["source"]["dataset_doi"] == plan["dataset_doi"],
         "same accepted TalTech source")
    scheme = read(parent / "protocol.json")
    producer.frozen(scheme, receipt["freeze_sha256"])
    source, daily, _ = producer.bind(scheme)
    outcome = read(parent / "results/study.json")
    need(outcome["freeze_sha256"] == receipt["freeze_sha256"] and sum(map(len, outcome["runs"])) == 56 and
         len(outcome["excluded"]) == 6 and sorted(map(len,outcome["runs"])) == [1,2,10,43],
         "frozen full calendar grouping")
    return source, daily, outcome, producer, verifier


def solve(plan, pin):
    source, daily, parent, producer, _ = admitted(plan)
    original, _, summary, grid, ceiling, inherited_capacity, archive, _ = source
    need(grid.seconds == 10 and inherited_capacity == Q("346.5")*grid.energy_units_per_Wh and len(archive) == 56,
         "frozen grid and inherited capacity")
    runs = parent["runs"]
    horizons = plan["arbitrary_order_day_limits"]
    cases = []
    for gate, arm, rate, placement in product(plan["gates_W"], plan["summaries"], plan["standby_mW"],
                                               plan["placements"]):
        cap = int(gate) * grid.power_units_per_W
        mode = original.ARMS.index(arm)
        levels = {row["date"]: row["basis_points"] for row in daily["by_gate"][gate][arm]["rows"]}
        need(list(levels) == list(archive), "same per-date targets")
        tapes = {day: summary.summaries(*archive[day], grid, ceiling)[mode] for day in levels}
        demand = {day: sum(request for request,_ in tape)*grid.bins*grid.efficiency_den for day,tape in tapes.items()}
        each, end = producer.expense(rate, placement, 24*3600//grid.seconds, grid)

        @cache
        def facts(reduction):
            result = {}
            for d, tape in tapes.items():
                parent_fact = producer.envelope(tape, max(0, levels[d]-reduction), cap, 0, each, end,
                                                grid.efficiency_num, grid.efficiency_den)
                item = Day(parent_fact.prefix, -parent_fact.headroom, parent_fact.gain,
                           parent_fact.drawdown, parent_fact.discharge)
                need(item.drawdown >= max(item.prefix, item.suffix) >= 0 and min(item.prefix,item.suffix) >= -item.gain,
                     "consistent robust day transfer")
                result[d] = item
            return result

        def indefinite_possible(reduction):
            return all(d.gain >= 0 and d.discharge <= cap for d in facts(reduction).values())

        highest = max(levels.values())
        least = producer.lattice_minimum(highest, indefinite_possible)
        need(least is None or indefinite_possible(least) and (least == 0 or not indefinite_possible(least-1)),
             "minimum reduction over any finite capacity")
        anchors = list(plan["reductions_basis_points"])
        anchors.extend([highest if least is None else least])
        if least:
            anchors.append(least-1)

        fixed = {}
        for name in ("chronological", "any_order"):
            prior = parent["by_gate"][gate][arm][name][placement]["by_rate_mW"][str(rate)]
            fixed[name] = prior.get("minimum_reduction_basis_points")
            anchor = fixed[name]
            anchors.append(highest if anchor is None else anchor)
            if anchor:
                anchors.append(anchor-1)

        outputs = {}
        for reduction in sorted(set(anchors)):
            flow = facts(reduction)
            answer = sizing(flow, runs, horizons, cap)
            answer["scheduled_service_Wh"] = Q(sum(demand[d]*max(0,levels[d]-reduction) for d in levels),
                                               grid.energy_units_per_Wh)
            if reduction == 0:
                answer["day_fact_columns"] = list(Day._fields)
                answer["by_date_integer_facts"] = flow
            outputs[str(reduction)] = answer
        for name, threshold in fixed.items():
            if threshold is None:
                need(not target_supported(outputs[str(highest)], inherited_capacity, name), "parent infeasible at zero service")
            else:
                need(target_supported(outputs[str(threshold)], inherited_capacity, name) and
                     (threshold == 0 or not target_supported(outputs[str(threshold-1)], inherited_capacity, name)),
                     "exact fixed-capacity parent frontier")
        cases.append({"gate_W": gate, "summary": arm, "standby_mW": rate, "placement": placement,
                      "inherited_fixed_capacity_minimum_reductions_bp": fixed,
                      "any_finite_capacity_indefinite_minimum_reduction_bp": least,
                      "all_service_removed_at_reduction_bp": highest, "anchors_by_reduction_bp": outputs})
    return {"study": plan["study"], "freeze_sha256": pin, "runs": runs, "excluded": parent["excluded"],
            "energy_units_per_Wh": grid.energy_units_per_Wh, "power_units_per_W": grid.power_units_per_W,
            "native_seconds": grid.seconds, "inherited_capacity_units": inherited_capacity, "cases": cases}


def attempt_record(plan, pin):
    return {"study": plan["study"], "freeze_sha256": pin, "state": "exclusive_first_capture"}


def replay_input(plan, freeze_pin, study_pin):
    verify(plan, freeze_pin)
    need(ATTEMPT.read_bytes() == encode(attempt_record(plan, freeze_pin)), "first attempt")
    need(digest(STUDY) == study_pin, "study pin")
    return read(STUDY)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("seal", "capture", "replay"))
    parser.add_argument("--freeze-sha256")
    parser.add_argument("--study-sha256")
    args = parser.parse_args()
    plan = read(HERE / "protocol.json")
    if args.action == "seal":
        need(not ATTEMPT.exists() and not STUDY.exists(), "study version already claimed")
        claim(FREEZE, freeze_record(plan))
        print(digest(FREEZE))
    elif args.action == "capture":
        verify(plan, args.freeze_sha256)
        need(not STUDY.exists(), "study version already captured")
        ATTEMPT.parent.mkdir(exist_ok=True)
        claim(ATTEMPT, attempt_record(plan, args.freeze_sha256))
        claim(STUDY, solve(plan, args.freeze_sha256))
        print(digest(STUDY))
    else:
        replay_input(plan, args.freeze_sha256, args.study_sha256)
        need(STUDY.read_bytes() == encode(solve(plan, args.freeze_sha256)), "byte-identical replay")
        print(args.study_sha256)


if __name__ == "__main__":
    main()
