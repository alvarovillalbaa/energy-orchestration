"""Calibrate causal reserve budgets and compare them on held-out days."""

import argparse
from collections import Counter
from fractions import Fraction
import json
from math import ceil
from pathlib import Path
from statistics import median

from battery import COMPONENTS, TICKS_PER_WH, capped, direct_rectangle, observed, physical_limits, propagate
from inputs import HERE, bind, cohort, digest, load, require


FROZEN = ("README.md", "protocol.json", "inputs.py", "battery.py", "run.py")
MODELS = ("propagated", "pooled", "conditioned")


def encoded(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), default=str) + "\n").encode()


def metrics(records):
    issued = [(reserves, failed) for reserves, failed in records if reserves is not None]

    def midpoint(values, divisor):
        return median([Fraction(v, divisor) for v in values])

    output = {
        "windows": len(records), "issued": len(issued),
        "refused": len(records) - len(issued), "covered": sum(not failed for _, failed in issued),
        "failure_counts_by_coordinate": dict(Counter(name for _, failed in issued for name in failed)),
    }
    if issued:
        output.update({
            "median_charge_reserve_W": midpoint((r[0] for r, _ in issued), 1000),
            "median_discharge_reserve_W": midpoint((r[1] for r, _ in issued), 1000),
            "median_initial_reserve_Wh": midpoint((r[2] for r, _ in issued), TICKS_PER_WH),
            "median_headroom_Wh": midpoint((r[3] for r, _ in issued), TICKS_PER_WH),
            "median_total_reserved_Wh": midpoint((r[2] + r[3] for r, _ in issued), TICKS_PER_WH),
        })
    return output


def budgets(plan, producer, calibration):
    days = len(calibration)
    rank = ceil((days + 1) * Fraction(plan["rank"]))
    require(rank == days == producer["calibration"]["constant"]["day_rank"], "same all-day finite calibration rank")
    samples = [(window, observed(window)[0]) for rows in calibration.values() for window in rows]
    global_rectangle, global_bindings = direct_rectangle(samples)
    by_regime = {}
    bindings = {}
    for regime in ("quiet_low", "quiet_generating", "variable"):
        selected = [item for item in samples if item[0].regime == regime]
        fit, witness = direct_rectangle(selected) if selected else (global_rectangle, global_bindings)
        by_regime[regime] = fit
        bindings[regime] = {"windows": len(selected), "bindings": witness}
    constant_scale = Fraction(producer["calibration"]["constant"]["multiplier"])
    constant_template = producer["fitted_widths_mW"]["constant"]["pooled"]
    require(len(constant_template[0]) == len(constant_template[1]) == 30, "exact producer power template")
    return global_rectangle, by_regime, constant_template, constant_scale, {
        "day_rank": rank, "pooled_bindings": global_bindings, "conditioned_bindings": bindings,
        "producer_multiplier": constant_scale,
    }, samples


def available(window, cap, fitted):
    pooled, conditioned, template, scale = fitted
    anchor = window.anchor
    if anchor > cap:
        return {name: None for name in MODELS}
    return {
        "propagated": propagate(anchor, cap, template, scale),
        "pooled": capped(pooled, anchor, cap),
        "conditioned": capped(conditioned[window.regime], anchor, cap),
    }


def evaluate(plan, producer, holdout, fitted):
    cap = plan["cap_W"] * 1000
    rows = {name: [] for name in MODELS}
    active_rows = {name: [] for name in MODELS}
    details = {}
    stats = Counter()
    net_witness = {"extra_initial_Wh": Fraction(0)}
    for day, windows in holdout.items():
        scores = {name: [] for name in MODELS}
        misses = {name: [] for name in MODELS}
        inherited = producer["heldout_day_scores"][day]["constant"]["headroom"]
        path_misses = set(inherited["miss_starts_s"]) | set(inherited["cap_refusal_starts_s"])
        for window in windows:
            plan_for_window = available(window, cap, fitted)
            actual, terminal = observed(window)
            peak = max(window.target)
            is_active = peak >= plan["active_W"] * 1000
            in_scope = max(window.anchor, peak) <= cap
            if in_scope:
                require(all(v <= b for v, b in zip(actual, physical_limits(window.anchor, cap), strict=True)),
                        "physical limits contain exact requirement on admitted target")
            stats["target_above_cap"] += peak > cap
            stats["anchor_above_cap"] += window.anchor > cap
            stats["active_windows"] += is_active
            stats["holdout_requirement_witnesses"] += 1
            stats["terminal_only_understates_initial"] += actual[2] > terminal
            stats["terminal_only_understates_initial_active"] += is_active and actual[2] > terminal
            shortfall = Fraction(actual[2] - terminal, TICKS_PER_WH)
            if shortfall > net_witness["extra_initial_Wh"]:
                net_witness = {
                    "day": day, "second": window.second, "actual_initial_Wh": Fraction(actual[2], TICKS_PER_WH),
                    "terminal_only_initial_Wh": Fraction(terminal, TICKS_PER_WH), "extra_initial_Wh": shortfall,
                }
            for arm, limits in plan_for_window.items():
                if limits is None:
                    causes = ["cap_refusal"]
                else:
                    causes = [name for name, x, y in zip(COMPONENTS, actual, limits, strict=True) if x > y]
                    if peak > cap:
                        causes.append("cap_target")
                if arm == "propagated" and window.second not in path_misses:
                    require(not causes, "covered EN-01 power path must fit all propagated reserves")
                stats["model_window_checks"] += 1
                entry = limits, causes
                scores[arm].append(entry)
                if is_active:
                    active_rows[arm].append(entry)
                if causes:
                    misses[arm].append({"second": window.second, "causes": causes})
        details[day] = {
            arm: {"windows": len(sets), "covered": sum(not flags for _, flags in sets), "misses": misses[arm]}
            for arm, sets in scores.items()
        }
        for arm in MODELS:
            rows[arm].extend(scores[arm])
    summaries = {
        name: {
            "all": metrics(rows[name]), "active": metrics(active_rows[name]),
            "fully_covered_days": sum(not result[name]["misses"] for result in details.values()),
        } for name in MODELS
    }
    return summaries, details, dict(stats), net_witness


def calculate(plan, producer, source, pin):
    require(Fraction(plan["charge_efficiency"]) == Fraction(plan["discharge_efficiency"]) == Fraction(9, 10),
            "inventory ticks correspond to the fixed efficiencies")
    parts = cohort(plan, source, producer)
    *fitted, fit_receipt, calibration = budgets(plan, producer, parts["calibration"])
    cap = plan["cap_W"] * 1000
    calibration_scope_misses = 0
    for window, actual in calibration:
        if max(window.anchor, *window.target) > cap:
            calibration_scope_misses += 1
            continue
        forecast = available(window, cap, fitted)
        require(all(all(a <= r for a, r in zip(actual, forecast[name], strict=True))
                    for name in ("pooled", "conditioned")), "attaining calibrated rectangles after clipping")
    summary, days, stats, diagnostic = evaluate(plan, producer, parts["holdout"], fitted)
    reference, conditioned = (summary[name] for name in ("propagated", "conditioned"))
    primary = (
        conditioned["active"]["median_total_reserved_Wh"] < reference["active"]["median_total_reserved_Wh"]
        and conditioned["fully_covered_days"] >= reference["fully_covered_days"]
    )
    return {
        "version": plan["version"], "freeze_sha256": pin, "producer_sha256": plan["producer_result_sha256"],
        "projection_sha256": plan["projection_sha256"],
        "calendar_days": {name: len(part) for name, part in parts.items()},
        "windows": {name: sum(map(len, part.values())) for name, part in parts.items()},
        "calibration": fit_receipt, "calibration_scope_misses": calibration_scope_misses,
        "primary_conditioned_meets_both_criteria": primary, "holdout_checks": stats,
        "terminal_only_largest_extra_initial": diagnostic, "summary": summary, "holdout_days": days,
        "units": {"power": "W at modeled AC bus", "inventory": "stored Wh", "ticks_per_Wh": TICKS_PER_WH},
    }


def freeze_payload(plan):
    return {"version": plan["version"], "before_first_reserve_comparison": True,
            "files_sha256": {name: digest(HERE / name) for name in FROZEN}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("freeze", "capture", "replay"))
    parser.add_argument("--freeze-sha256")
    parser.add_argument("--source-root", type=Path, default=HERE.parents[2])
    args = parser.parse_args()
    plan = load(HERE / "protocol.json")
    freeze = HERE / "freeze.json"
    if args.action == "freeze":
        with freeze.open("xb") as stream:
            stream.write(encoded(freeze_payload(plan)))
        print(digest(freeze))
        return
    pin = args.freeze_sha256
    require(digest(freeze) == pin and load(freeze) == freeze_payload(plan), "external pin and frozen files")
    out = HERE / "results"
    if args.action == "capture":
        out.mkdir()
        with (out / "first-attempt.json").open("xb") as stream:
            stream.write(encoded({"freeze_sha256": pin, "exclusive": True}))
    source, producer = bind(plan, args.source_root)
    body = encoded(calculate(plan, producer, source, pin))
    dest = out / "study.json"
    if args.action == "capture":
        with dest.open("xb") as stream:
            stream.write(body)
    else:
        require(body == dest.read_bytes(), "identical cross-repository replay")
    print(json.dumps({"status": "PASS", "freeze_sha256": pin, "study_sha256": digest(dest)}))


if __name__ == "__main__":
    main()
