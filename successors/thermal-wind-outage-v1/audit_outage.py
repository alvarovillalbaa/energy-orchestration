"""Verify exact outage budgets using backward reserve requirements."""

from collections import Counter
from fractions import Fraction as Q
from math import lcm

from audit_wind_floor import literal_paths
from run_wind_floor import ARMS, CAPS, need


def literal_audit_stock(path, grid, plant):
    headroom = [[grid-load+(wind if windy else 0) for load,wind in path]
                for windy in (True,False)]
    deltas = [[plant.hours*(h/plant.eta_discharge if h < 0 else min(h,plant.charge)*plant.eta_charge)
               for h in values] for values in headroom]
    bounds = plant.capacity,plant.opening,plant.closing
    scale = lcm(*(x.denominator for x in (*bounds,*deltas[0],*deltas[1])))
    vectors = [tuple(int(d*scale) if h >= -plant.discharge else None
                     for d,h in zip(values,slack,strict=True)) for values,slack in zip(deltas,headroom,strict=True)]
    return (*[int(x*scale) for x in bounds], *vectors)


def prior_stock(later, change, limit):
    if later is None or change is None:
        return None
    earlier = max(0,later-change)
    return earlier if earlier <= limit else None


def reserve(tape, capacity, closing):
    suffix = [closing]
    for delta in reversed(tape):
        suffix.append(prior_stock(suffix[-1],delta,capacity))
    return suffix[::-1]


def robust_reserve(normal, outage, capacity, closing, budget):
    suffix = [closing]*(budget+1)
    for a,b in zip(reversed(normal),reversed(outage),strict=True):
        values = [prior_stock(x,a,capacity) for x in suffix]
        for i in range(1,budget+1):
            spoiled = prior_stock(suffix[i-1],b,capacity)
            normal_required = values[i]
            values[i] = None if spoiled is None or normal_required is None else max(spoiled,normal_required)
        suffix = values
    return suffix[-1]


def verify_windows(normal, outage, cap, opening, closing, width):
    prefix = [opening]
    for a in normal:
        need(a is not None, "nominal discharge feasible within each quarter")
        prefix.append(min(cap,prefix[-1]+a))
    suffix = reserve(normal,cap,closing)
    for start in range(len(normal)-width+1):
        end = start+width
        local = suffix[end]
        for i in range(end-1,start-1,-1):
            local = prior_stock(local,outage[i],cap)
        need(local is not None and local <= prefix[start], "each boundary-length outage fits the causal reserve")
    return len(normal)-width+1


def failure(normal, outage, capacity, opening, closing, mask):
    tape = [b if mask & (1 << i) else a for i,(a,b) in enumerate(zip(normal,outage,strict=True))]
    at_start = reserve(tape,capacity,closing)[0]
    return at_start is None or at_start > opening


def verify_role(path, plant, proof, previous):
    grid = Q(previous["cap_kW"])
    need(Q(proof["cap_kW"]) == grid, "same inherited grid cap")
    capacity,opening,closing,normal,outage = literal_audit_stock(path,grid,plant)
    n = len(path)
    block, scattered = proof["contiguous"],proof["arbitrary"]
    interval, mask = proof["first_contiguous_failure"],proof["first_arbitrary_failure_mask"]
    floor = previous["minimum_fraction"]
    nominal_fails = failure(normal,outage,capacity,opening,closing,0)
    zero_fails = failure(normal,outage,capacity,opening,closing,(1 << n)-1)
    need(nominal_fails == (floor is None) and (not zero_fails) == (floor is not None and Q(floor)==0),
         "both independently reconstructed wind-floor controls")
    if nominal_fails:
        need(block is None and scattered is None and interval == [0,0] and mask == 0,
             "no claim at an already infeasible nominal cap")
        return {"nominal_exclusions":1}
    if not zero_fails:
        need(block == scattered == n and interval is None and mask is None, "all-loss realization dominates the two families")
        return {"all_outage_guarantees":1}
    need(type(block) is int and type(scattered) is int and 0 <= scattered <= block < n
         and type(mask) is int and 0 <= mask < 1 << n and mask.bit_count() == scattered+1,
         "exact registered budgets and first arbitrary failure roster")
    start,end = interval
    need(type(start) is int and type(end) is int and 0 <= start < end <= n and end-start == block+1,
         "contiguous counterexample has the first failing length")
    block_mask = ((1 << (end-start))-1) << start
    need(failure(normal,outage,capacity,opening,closing,block_mask)
         and failure(normal,outage,capacity,opening,closing,mask), "both direct counterexamples fail by stock or converter")
    lower = robust_reserve(normal,outage,capacity,closing,scattered)
    need(lower is not None and lower <= opening, "all placements at the reported budget preserve service")
    windows = verify_windows(normal,outage,capacity,opening,closing,block)
    return {"nontrivial_paired_budgets":1, "contiguous_boundary_windows_verified":windows,
            "arbitrary_backward_states_checked":n*(scattered+1), "counterexamples_verified":2}


def verify_summary(plan, rows, summary):
    keys = list(map(str,plan["outage_quarter_checkpoints"]))
    scopes = [("all_paths",rows)]
    scopes.extend((tag,[r for r in rows if r["forcing"]==tag]) for tag in {r["forcing"] for r in rows})
    need(set(summary["by_forcing"]) == {tag for tag,_ in scopes[1:]}, "complete forcing summary")
    for tag,group in scopes:
        cards = summary["all_paths"] if tag == "all_paths" else summary["by_forcing"][tag]
        need(set(cards) == set(CAPS), "complete cap summary")
        for cap in CAPS:
            output = cards[cap]
            paired = [(role[cap]["contiguous"],role[cap]["arbitrary"]) for row in group for role in row["arms"].values()]
            values = [(a,b) for a,b in paired if a is not None]
            gap = [a-b for a,b in values]
            need(output["paths"] == len(paired) and output["nominal_feasible"] == len(values)
                 and output["largest_budget_drop"] == max(gap,default=None)
                 and output["strictly_lower_arbitrary_budgets"] == sum(x > 0 for x in gap),
                 "paired and grouped difference summaries")
            for i,mode in enumerate(("contiguous","arbitrary")):
                bins = output["guarantee_counts"][mode]
                need(set(bins) == set(keys) and all(bins[k] == sum(v[i] >= int(k) for v in values) for k in keys),
                     "exact threshold counts")


def audit(plan, context, previous, study, marker, thermal_root):
    _, (inputs,_,_), _ = context
    plant = inputs[0]
    paths = literal_paths(thermal_root,plan["quarters_per_path"])
    need(all(study[k] == v for k,v in marker.items()), "same frozen outage result")
    counts = Counter()
    for old,row in zip(previous["rows"],study["rows"],strict=True):
        tag = old["forcing"]
        need(row["forcing"] == tag and row["dates"] == old["dates"] and set(row["arms"]) == set(ARMS),
             "same registered affected day and thermal arm cohort")
        for arm in ARMS:
            need(set(row["arms"][arm]) == set(CAPS), "every inherited cap checked")
            for cap in CAPS:
                counts.update(verify_role(paths[tag,arm],plant,row["arms"][arm][cap],old["arms"][arm][cap]))
                counts["inherited_cap_roles_verified"] += 1
    need(counts["inherited_cap_roles_verified"] == plan["site_paths"]*len(CAPS), "complete paired outcome count")
    verify_summary(plan,study["rows"],study["summary"])
    return {"status":"PASS",**counts}
