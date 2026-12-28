# Photovoltaic service with a common opening battery stock

Use the same recorded [TalTech power](https://data.taltech.ee/records/6hayh-x0h25),
generation summaries and battery parameters as the [summary-bounds study](../pv-summary-bounds-v1/README.md).
A trial opening applies to every generation profile compatible with
each summary and must also be reached at the end of the day.

## Exact opening band

For a fixed trace, let `a` denote the potential stock increment after
conversion and charge limit. Negative increments must be supplied in
full. Positive increments may be curtailed. With initial stock `s`,
work backward from a required terminal stock of `s`, replacing the
requirement `r` at each step by `max(0, r-a)`. This yields feasible
dispatch if the opening covers the first requirement and the
requirements stay within capacity. A forward dispatch can retain
only enough optional charge to meet the remaining requirements.
It reaches `s` exactly because initial stock is `s` and compulsory
actions can only lower stock.

Expanding the recurrence gives four tests in addition to converter
power. The day must have nonnegative potential stock change, each
ordinary interval drawdown must fit in capacity, every prefix loss
must fit in opening stock, and every suffix loss must fit in initial
headroom. The certified common opening interval is therefore
`[worst prefix loss, capacity - worst suffix loss]`, provided the
other tests pass. Extrema for these conditions can come from different
compatible traces. Each cut block uses its most negative increments
in the selected part, and each whole block uses its minimum total
increment, using the same extreme power multiset as the parent.

The intersection of daily bands preserves all daily guarantees that
were obtained when opening stock could depend on the trace. If that
intersection is empty, monotone search finds the smallest maximum
loss in basis points that gives a nonempty intersection. The shared
opening stock addresses an initial condition and leaves control
actions trace dependent.

```sh
python3.12 -B -m unittest discover -s tests
python3.12 -B study.py replay --freeze-sha256 <recorded-pin>
python3.12 -B audit.py
```

[Protocol](protocol.json) · [Findings](../../docs/results/2026/11-26/pv-common-opening-findings.md) ·
[Verification](../../docs/results/2026/11-26/pv-common-opening-verification.json)
