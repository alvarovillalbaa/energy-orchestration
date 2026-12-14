"""Verify exact cap minima by backward reserves and failing-tape bounds."""

from collections import Counter
from fractions import Fraction as Q
from itertools import combinations

from run_import import MODES, encode, frontier, inherited_checks, need, summary
from audit_no_preview import verify_cap
from audit_outage import literal_audit_stock, literal_paths, reserve, robust_reserve, verify_windows
from grid_cap import Plant, minimum_cap


def admitted_trace(path, mask, budget, mode):
    n = len(path)
    need(type(mask) is int and 0 <= mask < 1 << n and mask.bit_count() <= budget, "lower witness uses a valid outage budget")
    lost = [i for i in range(n) if mask & (1 << i)]
    if lost and mode == "contiguous":
        need(lost[-1]-lost[0]+1 == len(lost), "lower witness is a single outage block")
    return tuple(load if i in lost else load-wind for i, (load, wind) in enumerate(path))


def check_card(path, plant, proof, budget, mode, counts):
    loads = admitted_trace(path, proof["outage_mask"], budget, mode)
    cap, _ = verify_cap(loads, plant, proof)
    counts["sharp_lower_witnesses_checked"] += 1
    counts[proof["lower_certificate"]["kind"]] += 1
    capacity, opening, closing, normal, outage = literal_audit_stock(path, cap, plant)
    nominal = reserve(normal, capacity, closing)[0]
    need(nominal is not None and nominal <= opening, "the zero-outage tape can serve")
    if mode == "contiguous":
        counts["contiguous_windows_checked"] += verify_windows(normal, outage, capacity, opening, closing, budget)
    else:
        lower = robust_reserve(normal, outage, capacity, closing, budget)
        need(lower is not None and lower <= opening, "backward reserve serves at all outage placements")
        counts["arbitrary_backward_states_checked"] += len(path)*(budget+1)
    return cap


def small_full_enumeration():
    exact = Plant(Q(1), Q(3), Q(3, 2), Q(3, 2), Q(3), Q(3), Q(1), Q(1))
    lossy = Plant(Q(1, 4), Q(1), Q(1, 2), Q(3, 4), Q(2), Q(5, 2), Q(9, 10), Q(19, 20))
    cases = (
        (exact, ((3, 2), (Q(6, 5), Q(1, 5)), (3, 2), (Q(6, 5), Q(1, 5)))),
        (lossy, ((3, 1), (2, 2), (4, 1), (2, 1), (3, 1))),
        (lossy, ((1, 1), (5, 2), (3, 1), (1, 0), (3, 2))),
        (lossy, ((4, 0), (0, 0), (3, 2), (Q(15, 4), 1), (0, 0))),
    )
    checked = 0
    strict = 0
    for plant, path in cases:
        n = len(path)
        caps = frontier(path, plant, tuple(range(n+1)))
        masks = {tuple(indices): minimum_cap(tuple(Q(load if i in indices else load-wind) for i, (load, wind) in enumerate(path)),
                                               plant)["with_battery_kW"]
                 for width in range(n+1) for indices in combinations(range(n), width)}
        for width in range(n+1):
            block_cap = max(v for mask, v in masks.items()
                            if len(mask) <= width and (not mask or mask[-1]-mask[0]+1 == len(mask)))
            any_cap = max(v for mask, v in masks.items() if len(mask) <= width)
            for mode, expected in zip(MODES, (block_cap, any_cap), strict=True):
                need(caps[str(width)][mode]["with_battery_kW"] == expected, "full explicit outage enumeration matches inverse")
                checked += 1
            strict += any_cap > block_cap
    need(strict > 0, "enumeration includes a strict placement penalty")
    return checked


def audit(plan, context, anchors, old, saved, marker, thermal_root):
    _, (inputs, _, _), _ = context
    plant = inputs[0]
    paths = literal_paths(thermal_root, plan["quarters_per_path"])
    edges = saved["caps"]
    need(all(saved[k] == v for k, v in marker.items())
         and len(paths) == len(set(paths.values())) == plan["distinct_zero_solar_traces"]
         and set(paths) == {(tag, arm) for tag, roles in edges.items() for arm in roles},
         "same frozen outcome and complete independently assembled trace set")
    need(saved["inherited_date_rows_by_forcing"] == dict(Counter(row["forcing"] for row in old["rows"])),
         "preserve all inherited date comparisons")
    counts = Counter()
    widths = plan["outage_quarters"]
    endpoints = set(map(str, widths))
    for (tag, arm), path in paths.items():
        records = edges[tag][arm]
        need(records.keys() == endpoints, "check every registered budget")
        last_block = last_any = Q(0)
        for budget in widths:
            row = records[str(budget)]
            need(row.keys() == set(MODES), "check both outage families")
            block = check_card(path, plant, row["contiguous"], budget, "contiguous", counts)
            scattered = check_card(path, plant, row["arbitrary"], budget, "arbitrary", counts)
            need(block >= last_block and scattered >= last_any and scattered >= block, "nested wind uncertainty sets")
            last_block, last_any = block, scattered
    parity = inherited_checks(plan, edges, anchors, old)
    need(saved["inherited_controls"] == parity and encode(saved["summary"]) == encode(summary(edges, widths)),
         "verified caps reproduce the paired and common summaries")
    counts["small_exhaustive_controls"] = small_full_enumeration()
    return {"status": "PASS", **parity, **counts}
