"""Terminal reserve interpolation and chronological selection."""

from fractions import Fraction as Q
from math import ceil


def terminal(opening, reserve, retained):
    return reserve + ceil(max(0, opening - reserve) * retained)


def designs(plan):
    return [(keep, need) for keep in plan["opening_excess_retained"] for need in plan["history_required_days"]]


def reference(plan):
    return plan["reference"]["retained"], plan["reference"]["history_required"]


def select(summaries, benchmark):
    minimum = summaries[benchmark]["full_service_and_reserve"]
    qualified = [key for key, values in summaries.items() if values["full_service_and_reserve"] >= minimum]

    def rank(key):
        score = summaries[key]
        return score["delivered_Wh"], -score["unmet_Wh"], key[1], Q(key[0])

    return max(qualified, key=rank)
