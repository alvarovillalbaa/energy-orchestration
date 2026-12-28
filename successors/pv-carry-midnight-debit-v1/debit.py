"""Exact midnight debit limits for finite runs and repeated day profiles."""

from fractions import Fraction as Q
from math import floor


def finite(stock, runs, loss):
    required = {}
    failed = []
    for run in runs:
        threshold = 0
        for i, day in reversed(list(enumerate(run))):
            item = stock[day]
            closing = threshold + loss if i + 1 < len(run) else 0
            if closing > item.headroom:
                failed.append({"date": day, "needed_terminal_units": closing, "reachable_terminal_floor_units": item.headroom})
            threshold = max(item.prefix, closing - item.gain)
            required[day] = (threshold, closing)
    return {"feasible": not failed, "blocking_handoffs": sorted(failed, key=lambda r: r["date"])}, required


def repeatable(stock, loss):
    required = max(s.prefix for s in stock.values())
    headroom = min(s.headroom for s in stock.values())
    gain = min(s.gain for s in stock.values())
    status = {"feasible": required + loss <= headroom and loss <= gain, "required_opening_units": required,
              "lowest_reachable_terminal_floor_units": headroom, "lowest_daily_gain_units": gain,
              "weak_recharge_dates": [d for d, s in stock.items() if s.gain < loss],
              "opening_dates": [d for d, s in stock.items() if s.prefix == required],
              "terminal_dates": [d for d, s in stock.items() if s.headroom == headroom]}
    return status, dict.fromkeys(stock, (required, required + loss))


def finite_limit(stock, runs):
    worst = None
    for run in runs:
        for i, earlier in enumerate(run[:-1]):
            carried_gain = 0
            for offset, later in enumerate(run[i + 1:], start=1):
                rate = Q(stock[earlier].headroom + carried_gain - stock[later].prefix, offset)
                card = (rate, earlier, later, offset)
                if worst is None or card < worst:
                    worst = card
                carried_gain += stock[later].gain
    if worst is None:
        raise ValueError("at least one observed midnight is required")
    rate, first, last, seams = worst
    return {"max_debit_units": floor(rate) if rate >= 0 else None, "limiting_rate_units": rate,
            "binding": {"earlier": first, "later": last, "midnight_links": seams}}


def repeated_limit(stock):
    most_required = max(s.prefix for s in stock.values())
    least_terminal = min(s.headroom for s in stock.values())
    least_recharge = min(s.gain for s in stock.values())
    seam = least_terminal - most_required
    amount = min(seam, least_recharge)
    kind = "both" if seam == least_recharge else "handoff" if seam < least_recharge else "recharge"
    return {"max_debit_units": amount if amount >= 0 else None,
            "handoff_margin_units": seam, "recharge_margin_units": least_recharge, "binding": kind}
