"""Independently recover worst DC converter power from affine intersections."""

from collections import Counter
from fractions import Fraction as Q
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import sys


HERE = Path(__file__).resolve().parent


def exact(raw):
    if isinstance(raw, dict):
        return Q(int(raw["numerator_hex"], 16), int(raw["denominator_hex"], 16))
    return Q(raw)


def extreme(lines, length, envelope, outer):
    """Find the extremum of an affine envelope without reconstructing its pieces."""
    times = {Q(0), Q(length)}
    for (a, b), (c, d) in combinations(lines, 2):
        if b != d:
            intersect = (c - a) / (b - d)
            if 0 < intersect < length:
                times.add(intersect)
    return outer(envelope(a + b * t for a, b in lines) for t in times)


def per_link(g0, g1, target, length, ramp):
    target_slope = (target - g0) / length
    if ramp == 0:
        return max(0, g1 - target), max(0, target - g1)
    upper = [(Q(0), ramp - target_slope), (g1 + ramp * length - g0, -ramp - target_slope)]
    lower = [(-g0, -target_slope), (Q(0), -ramp - target_slope),
             (g1 - ramp * length - g0, ramp - target_slope)]
    return max(0, extreme(upper, length, min, max)), max(0, -extreme(lower, length, max, min))


def audit(artifact, result):
    plan = json.loads((HERE / "protocol.json").read_bytes())
    payload = artifact.read_bytes()
    if sha256(payload).hexdigest() != result["source_sha256"] or result["source_sha256"] != plan["producer_artifact_sha256"]:
        raise ValueError("Input provenance differs")
    source = json.loads(payload)
    counts = Counter()
    for run, row in zip(source["runs"], result["runs"], strict=True):
        if row["first_edge"] != run["links"][0][0]:
            raise ValueError("Run order differs")
        ramp = Q(run["ramp_1x_W_per_s"])
        for case, bound in (("linear", 0), ("ramp_1x", ramp), ("ramp_2x", 2 * ramp)):
            for index, arm in enumerate(source["arms"]):
                powers = (
                    per_link(Q(a), Q(b), Q(forecasts[index]), source["step_s"], bound)
                    for _, a, b, *forecasts in run["links"]
                )
                charge, discharge = (max(stage) for stage in zip(*powers, strict=True))
                actual = row["scores"][case][arm]
                if charge != exact(actual["required_charge_W"]) or discharge != exact(actual["required_discharge_W"]):
                    raise ValueError((row["first_edge"], case, arm, "directional power"))
                counts["power_pairs"] += 1
                for watts in plan["power_gate_W_each_direction"]:
                    gate = actual["power_gates"][str(watts)]
                    if gate["capture_feasible"] != (max(charge, discharge) <= watts):
                        raise ValueError((row["first_edge"], case, arm, watts, "capture gate"))
                    if (gate["spill_storage"] is not None) != (discharge <= watts):
                        raise ValueError((row["first_edge"], case, arm, watts, "spill gate"))
                    counts["power_gate_pairs"] += 1
    return {"status": "PASS", "method": "independent envelope intersections before extrema", "counts": dict(counts)}


if __name__ == "__main__":
    path = Path(sys.argv[1])
    result = json.loads((HERE / "results/study.json").read_bytes())
    print(json.dumps(audit(path, result), indent=2, sort_keys=True))
