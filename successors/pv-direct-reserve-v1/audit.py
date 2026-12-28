"""Check issued reserves with a backward feasible-inventory interval."""

import argparse
from collections import Counter
from fractions import Fraction
import json
from pathlib import Path

from inputs import HERE, bind, cohort, load


COORDINATES = ("charge_mW", "discharge_mW", "initial_ticks", "headroom_ticks")


def budgets(plan, result, producer, window):
    anchor = window.anchor
    maximum = plan["cap_W"] * 1000
    headroom = maximum - anchor
    if headroom < 0:
        return {arm: None for arm in result["summary"]}
    physical = (headroom, anchor, 3000 * anchor, 2430 * headroom)
    saved = result["calibration"]
    rectangles = {
        "pooled": saved["pooled_bindings"],
        "conditioned": saved["conditioned_bindings"][window.regime]["bindings"],
    }
    output = {
        arm: tuple(min(d[key]["value"], limit) for key, limit in zip(COORDINATES, physical, strict=True))
        for arm, d in rectangles.items()
    }
    low, high = producer["fitted_widths_mW"]["constant"]["pooled"]
    factor = Fraction(producer["calibration"]["constant"]["multiplier"])
    lower = [max(0, anchor - factor * w) for w in low]
    upper = [min(maximum, anchor + factor * w) for w in high]
    output["propagated"] = (max(upper) - anchor, anchor - min(lower),
                            100 * (30 * anchor - sum(lower)), 81 * (sum(upper) - 30 * anchor))
    return output


def backward(target, anchor, cap, reserve):
    if reserve is None or max(target) > cap:
        return False
    charge, discharge, initial, headroom = reserve
    upper = capacity = initial + headroom
    lower = 0
    for generator in reversed(target):
        c = max(0, generator - anchor)
        d = max(0, anchor - generator)
        if c > charge or d > discharge:
            return False
        delta = 81 * c - 100 * d
        lower = max(0, lower - delta)
        upper = min(capacity, upper - delta)
        if lower > upper:
            return False
    return lower <= initial <= upper


def audit(root):
    plan = load(HERE / "protocol.json")
    result = load(HERE / "results/study.json")
    source, producer = bind(plan, root)
    inputs = cohort(plan, source, producer)
    counts = Counter()
    for day, windows in inputs["holdout"].items():
        failures = {model: [] for model in result["summary"]}
        for window in windows:
            matches = budgets(plan, result, producer, window)
            for arm, r in matches.items():
                if not backward(window.target, window.anchor, plan["cap_W"] * 1000, r):
                    failures[arm].append(window.second)
                counts["heldout_model_windows"] += 1
        for arm, misses in failures.items():
            reported = result["holdout_days"][day][arm]
            if misses != [row["second"] for row in reported["misses"]] or len(windows) - len(misses) != reported["covered"]:
                raise ValueError((day, arm, "independent feasible-window mismatch"))
        counts["heldout_days"] += 1
    return {"status": "PASS", "method": "backward feasible stock with terminal inventory free", "counts": dict(counts)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", type=Path, default=HERE.parents[2])
    print(json.dumps(audit(parser.parse_args().source_root), sort_keys=True))
