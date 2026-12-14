"""Verify minimal integer counts and work thresholds by multiplication."""

from fractions import Fraction as Q

from run_count import require


def audit(plan, inputs, traces, marker, saved):
    require(all(saved[k] == v for k, v in marker.items())
            and Q(saved["AC_discharge_W"]) == inputs["power"]
            and Q(saved["discharge_efficiency"]) == inputs["efficiency"]
            and {k: Q(v) for k, v in saved["AC_deliverable_cases_Wh"].items()} == inputs["capacities"]
            and saved["units"] == plan["units"]
            and set(saved["rates"]) == set(traces), "same comparison and boundaries")
    demand = inputs["power"]
    checks = count_frontiers = cutoff_scans = 0
    for rate, rows in traces.items():
        card = saved["rates"][rate]
        require(set(card["cases"]) == set(inputs["capacities"]), "all capacity endpoints")
        for key, stock in inputs["capacities"].items():
            trial = card["cases"][key]
            conditions = trial["by_cutoff"]
            for (cutoff, p, a, b), (v, lower, upper) in zip(rows, conditions, strict=True):
                require(v == cutoff and 0 < lower <= upper, "same cutoff and ordered counts")
                for n, work in ((lower, b), (upper, a)):
                    require(type(n) is int and n*p >= demand and n*work >= stock
                            and ((n-1)*p < demand or (n-1)*work < stock), "direct integer minimality")
                    checks += 1
            minimum = trial["minimum_strings"]
            for i, label in ((1, "possible"), (2, "guaranteed")):
                root = minimum[i-1]
                found = [record[0] for record in conditions if record[i] == root]
                require(found and found == trial[f"minimum_{label}_cutoffs_mV"]
                        and all(record[i] >= root for record in conditions), "global minimum and all its cutoffs")
            n = minimum[1]
            choice = trial["best_uniform_resource_derating"]
            chosen = choice["cutoff_mV"]
            allowed = Q(choice["fraction"])
            all_margins = {c: min((n*p-demand)/(n*p), (n*a-stock)/(n*a)) for c, p, a, _ in rows}
            sufficient = [c for c, m in all_margins.items() if m >= 0]
            require(sufficient == trial["minimum_guaranteed_cutoffs_mV"] and chosen in sufficient
                    and allowed == all_margins[chosen] == max(all_margins.values())
                    and chosen == min(c for c, m in all_margins.items() if m == allowed),
                    "largest guaranteed derating with the declared cutoff tie rule")
        frontier = card["stock_thresholds_by_string_count"]
        first, last = frontier[0][0], card["cases"]["fixed"]["minimum_strings"][1]
        require(all((first-1)*p < demand for _, p, _, _ in rows), "all lower counts miss the power floor")
        for n, (saved_n, cut, lo, hi) in zip(range(first, last+1), frontier, strict=True):
            eligible = [(v, n*a, n*b) for v, p, a, b in rows if n*p >= demand]
            require(eligible and saved_n == n and cut == min(v for v, _, _ in eligible)
                    and Q(lo) == max(a for _, a, _ in eligible) and Q(hi) == max(b for _, _, b in eligible)
                    and (cut, Q(lo), Q(hi)) in eligible, "literal maximum AC stock at each count")
            count_frontiers += 1
            cutoff_scans += len(rows)
    return {"status": "PASS", "integer_minima_checked": checks, "stock_thresholds_checked": count_frontiers,
            "frontier_cutoffs_scanned": cutoff_scans}
