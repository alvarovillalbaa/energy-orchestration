"""Bind the EN-01 schedule export and score continuous EN-03 firming."""

import argparse
from datetime import datetime
from fractions import Fraction as Q
from hashlib import sha256
import json
from pathlib import Path

from storage import capture, envelopes, lossless_knot_bound, mismatch, prefixes, require, spillage


HERE = Path(__file__).resolve().parent
FROZEN = ("README.md", "protocol.json", "run.py", "storage.py")
UNITS = {"power": "W DC per module", "energy": "Wh DC per module", "time": "s", "ramp": "W/s"}


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def load(path):
    return json.loads(path.read_bytes())


def encode_fraction(value):
    if not isinstance(value, Q):
        raise TypeError(f"Unexpected result type {type(value).__name__}")
    if max(value.numerator.bit_length(), value.denominator.bit_length()) <= 2048:
        return str(value)
    return {"numerator_hex": hex(value.numerator), "denominator_hex": hex(value.denominator)}


def encoded(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), default=encode_fraction) + "\n").encode()


def bind(plan, artifact_override=None):
    path = artifact_override if artifact_override is not None else HERE.parents[2] / plan["producer_artifact"]
    require(digest(path) == plan["producer_artifact_sha256"], "immutable EN-01 artifact")
    source = load(path)
    require(source["version"] == plan["producer_version"] and source["units"] == UNITS,
            "shared version and exact units")
    require(source["counts"] == {"runs": plan["expected_runs"], "links": plan["expected_links"]},
            "declared source roster")
    require(len(source["runs"]) == plan["expected_runs"] and
            sum(len(run["links"]) for run in source["runs"]) == plan["expected_links"],
            "complete run and link roster")
    require(source["step_s"] == 300 and source["ramp_factors"] == [1, 2] and len(set(source["arms"])) == 4,
            "matching source cadence, ramp factors and arms")
    return source


def trajectories(links, seconds, rate):
    cases = {"linear": [([(Q(0), p), (Q(seconds), q)], [(Q(0), p), (Q(seconds), q)])
                       for _, p, q, *_ in links]}
    for factor in (1, 2):
        cases[f"ramp_{factor}x"] = [envelopes(p, q, seconds, factor * rate) for _, p, q, *_ in links]
    return cases


def score_case(paths, links, arm_index, seconds, eta_c, eta_d, limits, knot_bound):
    lows, highs = [
        [mismatch(pair[side], p, forecasts[arm_index], seconds)
         for pair, (_, p, _, *forecasts) in zip(paths, links, strict=True)]
        for side in (0, 1)
    ]
    charge_W = max(Q(0), *(v for path in highs for _, v in path))
    discharge_W = max(Q(0), *(-v for path in lows for _, v in path))
    ideal_low, low_deltas = prefixes(lows, seconds, Q(1), Q(1))
    ideal_high, high_deltas = prefixes(highs, seconds, Q(1), Q(1))
    require(lossless_knot_bound(low_deltas, high_deltas) == knot_bound,
            "lossless sampled-knot result matches accepted EN-01 reference")
    ideal_cap = capture(ideal_low, ideal_high)["capacity_Wh"]
    require(ideal_cap >= knot_bound, "continuous lossless condition includes knots")
    low, _ = prefixes(lows, seconds, eta_c, eta_d)
    high, _ = prefixes(highs, seconds, eta_c, eta_d)
    no_spill = capture(low, high)
    gates = {}
    for limit in limits:
        can_discharge = discharge_W <= limit
        can_capture = can_discharge and charge_W <= limit
        capped, _ = prefixes(lows, seconds, eta_c, eta_d, limit)
        spill = spillage(capped) if can_discharge else None
        if can_capture:
            require(spill["capacity_Wh"] <= no_spill["capacity_Wh"], "spill contains no-spill dispatch choices")
        gates[limit] = {"capture_feasible": can_capture, "spill_storage": spill}
    return {
        "required_charge_W": charge_W, "required_discharge_W": discharge_W,
        "capture_storage": no_spill, "lossless_continuous_capacity_Wh": ideal_cap,
        "lossless_knot_capacity_Wh": knot_bound, "power_gates": gates,
    }


def summarize(rows, cases, arms, limits):
    output = {}
    for case in cases:
        output[case] = {}
        for arm in arms:
            entries = [row["scores"][case][arm] for row in rows]
            gate_summary = {}
            for limit in limits:
                eligible = [v for v in entries if v["power_gates"][limit]["spill_storage"] is not None]
                both = [v for v in entries if v["power_gates"][limit]["capture_feasible"]]
                gate_summary[limit] = {
                    "capture_runs": len(both), "spill_runs": len(eligible),
                    "maximum_capacity_Wh_over_spill_feasible_runs": max(
                        (v["power_gates"][limit]["spill_storage"]["capacity_Wh"] for v in eligible), default=None
                    ),
                    "strict_capacity_reductions_on_matched_feasible_runs": sum(
                        v["power_gates"][limit]["spill_storage"]["capacity_Wh"] < v["capture_storage"]["capacity_Wh"]
                        for v in both
                    ),
                }
            output[case][arm] = {
                "maximum_charge_W": max(x["required_charge_W"] for x in entries),
                "maximum_discharge_W": max(x["required_discharge_W"] for x in entries),
                "maximum_capture_capacity_Wh": max(x["capture_storage"]["capacity_Wh"] for x in entries),
                "continuous_lossless_capacity_strictly_above_knots_runs": sum(
                    x["lossless_continuous_capacity_Wh"] > x["lossless_knot_capacity_Wh"] for x in entries
                ),
                "power_gates": gate_summary,
            }
    return output


def calculate(plan, source, pin):
    rows = []
    seconds = source["step_s"]
    eta_c, eta_d = Q(plan["charge_efficiency"]), Q(plan["discharge_efficiency"])
    limits = plan["power_gate_W_each_direction"]
    require(0 < eta_c <= 1 and 0 < eta_d <= 1 and all(v > 0 for v in limits)
            and plan["primary_gate_W"] in limits, "positive finite stage efficiencies and power gates")
    arms = source["arms"]
    previous_edge = None
    for run in source["runs"]:
        links = [(int(edge), *map(Q, values)) for edge, *values in run["links"]]
        require(all(len(row) == len(arms) + 3 and min(row[1:]) >= 0 for row in links), "valid exact DC tape")
        require(all(b[0] == a[0] + 1 and b[1] == a[2] for a, b in zip(links, links[1:])),
                "continuous admitted observations")
        require(previous_edge is None or previous_edge + 1 < links[0][0], "gaps stay disjoint")
        previous_edge = links[-1][0]
        start = datetime.fromisoformat(run["left_source_label"])
        end = datetime.fromisoformat(run["right_source_label"])
        require((end - start).total_seconds() == len(links) * seconds, "run duration")
        speed = Q(run["ramp_1x_W_per_s"])
        require(speed == max(Q(source["ramp_floor_W_per_s"]), *(abs(q - p) / seconds for _, p, q, *_ in links)),
                "retrospective source ramp reproduced")
        cases = trajectories(links, seconds, speed)
        knots = run["lossless_knot_capacity_Wh"]
        scores = {
            case: {arm: score_case(paths, links, i, seconds, eta_c, eta_d, limits, Q(knots[arm][case]))
                   for i, arm in enumerate(arms)}
            for case, paths in cases.items()
        }
        rows.append({
            "left_source_label": run["left_source_label"], "right_source_label": run["right_source_label"],
            "first_edge": links[0][0], "links": len(links), "scores": scores,
        })
    return {
        "version": plan["version"], "freeze_sha256": pin, "source_sha256": plan["producer_artifact_sha256"],
        "counts": {"runs": len(rows), "links": source["counts"]["links"],
                   "scored_arm_run_cases": len(rows) * len(arms) * len(cases)},
        "summary": summarize(rows, cases, arms, limits), "runs": rows,
    }


def freeze_payload(plan):
    return {"version": plan["version"], "before_first_dispatch_calculation": True,
            "files_sha256": {name: digest(HERE / name) for name in FROZEN}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("freeze", "capture", "replay"))
    parser.add_argument("--freeze-sha256")
    parser.add_argument("--input", type=Path)
    args = parser.parse_args()
    plan = load(HERE / "protocol.json")
    freeze = HERE / "freeze.json"
    if args.action == "freeze":
        with freeze.open("xb") as stream:
            stream.write(encoded(freeze_payload(plan)))
        print(digest(freeze))
        return
    pin = args.freeze_sha256
    require(digest(freeze) == pin and load(freeze) == freeze_payload(plan), "frozen comparison and external pin")
    out = HERE / "results"
    if args.action == "capture":
        out.mkdir()
        with (out / "first-attempt.json").open("xb") as stream:
            stream.write(encoded({"freeze_sha256": pin, "exclusive": True}))
    result = encoded(calculate(plan, bind(plan, args.input), pin))
    dest = out / "study.json"
    if args.action == "capture":
        with dest.open("xb") as stream:
            stream.write(result)
    else:
        require(result == dest.read_bytes(), "byte-identical scientific replay")
    print(json.dumps({"status": "PASS", "freeze_sha256": pin, "study_sha256": digest(dest)}))


if __name__ == "__main__":
    main()
