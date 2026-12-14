"""Check every preparation suffix using forward energy inequalities."""

import argparse
from collections import Counter
from datetime import date, timedelta
from fractions import Fraction as Q
from itertools import accumulate

from run_preparation import DAY_SLOTS, admit, arguments, bind, encode, evaluate, need, recorded
from audit_grid_cap import backward


def increments(tape, cap, plant):
    return [plant.hours * min((cap - n) / plant.eta_discharge, (cap - n) * plant.eta_charge,
                              plant.charge * plant.eta_charge) for n in tape]


def forward_capacities(tape, cap, plant, target, service_capacity):
    cumulative = list(accumulate(increments(tape, cap, plant), initial=Q(0)))
    last_power_failure = max((i for i, n in enumerate(tape) if n - cap > plant.discharge), default=-1)
    result = [None] * (len(tape) + 1)
    for start in range(last_power_failure + 1, len(cumulative)):
        prefix = cumulative[start:]
        unbounded_terminal = plant.opening + prefix[-1] - prefix[0]
        if unbounded_terminal < target or plant.opening + min(prefix) < prefix[0]:
            continue
        peak = prefix[0]
        drawdown = Q(0)
        for stock in prefix[1:]:
            peak = max(peak, stock)
            drawdown = max(drawdown, peak - stock)
        result[start] = max(plant.opening, service_capacity, drawdown, target + peak - prefix[-1])
    return result


def reachable(tape, cap, plant, capacity):
    lo = hi = plant.opening
    for power, increment in zip(tape, increments(tape, cap, plant), strict=True):
        if power - cap > plant.discharge:
            return None
        hi = min(capacity, hi + increment)
        lo = max(0, lo + min(0, increment))
        if hi < lo:
            return None
    return lo, hi


def audit(plant, solar, series, prior, result, marker):
    expected = evaluate(plant, solar, series, prior, marker, solver=forward_capacities)
    need(encode(expected) == encode(result), "all suffix bounds and summaries match the forward inequalities")
    cells = solar[2]
    counts = Counter()
    for row in result["rows"]:
        d1, d2 = row["dates"]
        tag = row["forcing"]
        before = (date.fromisoformat(d1) - timedelta(days=1)).isoformat()
        previous = cells.get((before, d1))
        if previous is None:
            need(row["preparation_date"] is None, "missing prior date stays in cohort")
            counts["missing_predecessor_rows"] += 1
            continue
        need(row["preparation_date"] == before and previous[DAY_SLOTS:] == cells[d1, d2][:DAY_SLOTS],
             "consecutive recorded prior profile plus identical overlapping day")
        prep = [n - p for n, p in zip(series[tag, "baseline"][:DAY_SLOTS], previous[:DAY_SLOTS], strict=True)]
        service = [n - p for n, p in zip(series[tag, "treatment"], cells[d1, d2], strict=True)]
        for case in row["cases"].values():
            counts["exact_start_boundaries_checked"] += DAY_SLOTS + 1
            latest = case["latest_with_inherited_capacity"]
            if latest is None:
                continue
            cap, nameplate, target = map(Q, (case["cap_kW"], case["inherited_capacity_kWh"], case["target_kWh"]))
            lo, hi = reachable(prep[latest:], cap, plant, nameplate)
            need(lo <= target <= hi, "continuous reachable set includes exact treatment opening")
            prepared = plant._replace(capacity=nameplate, opening=target, closing=target)
            need(backward(service, cap, prepared), "full service restores the exact prepared opening")
            counts["preparation_and_service_witnesses"] += 1
        counts["eligible_predecessor_rows"] += 1
    return {"status": "PASS", **counts}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    arguments(cli)
    cli.add_argument("--freeze-sha256", required=True)
    cli.add_argument("--study-sha256", required=True)
    args = cli.parse_args()
    *inputs, freeze = bind(args.thermal_root, args.solar_root)
    marker = admit(freeze, args.freeze_sha256)
    saved = recorded(marker, args.study_sha256)
    report = audit(*inputs, saved, marker)
    print(encode(report | {"study_sha256": args.study_sha256}).decode(), end="")


if __name__ == "__main__":
    main()
