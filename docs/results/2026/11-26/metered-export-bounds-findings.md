# Export-cap bounds from directional meters

For a hypothetical 2.1 kW export cap, netting each hour's import and
export before applying the cap falls below the attainable range in
2,992 hours and above it in 126. The primary model assumes maximum
export and import power of 6 and 12 kW and a single direction at a time.
It admits 14,996 of 15,048 nominal hours on 627 complete site-days.
Among the 4,911 admitted hours where both registers advance, 3,118
net-first estimates fall outside the range. [CoSSMic household counters](https://data.open-power-system-data.org/household_data/2020-04-15)

| Household | Admitted hours | Mixed direction | Net below | Net above | Directional above |
|---|---:|---:|---:|---:|---:|
| Residential 3 | 7,056 | 1,759 | 744 | 39 | 46 |
| Residential 4 | 2,396 | 660 | 377 | 52 | 59 |
| Residential 6 | 5,544 | 2,492 | 1,871 | 35 | 37 |
| Pooled | 14,996 | 4,911 | 2,992 | 126 | 142 |

On the compatible hours, the sum of capped export can range from
1,912.955 to 4,711.499 kWh under the primary assumptions. The
net-first total is 4,365.345 kWh, within the pooled interval.
Clipping the directional export average gives 4,712.868 kWh and
exceeds the upper bound by 1.369 kWh. All 52 incompatible hours
belong to Residential 4 and stay outside these energy totals.

## Bounds and examples

The meter identifies import energy `I` and export energy `E`
over a nominal duration `T`. With export power at most `Ue`,
clipping at `C` preserves at least the fraction `min(1,C/Ue)`
of every exported unit. Running at `Ue` for `E/Ue` attains
that bound. With exclusive directions, import needs at least
`I/Ui` hours. The cap then permits at most `C × (T − I/Ui)`
export, also bounded by the register `E`. Spreading `E` at
constant rate over that available time attains the upper bound.
Varying export duration between the two constructions fills the
closed range. Hours where both rate-limited durations cannot fit
are incompatible with the envelope.

One hour gives 0.810 kWh of import and 0.825 kWh of export. Netting
yields 0.015 kWh, below the attainable 0.289–0.825 kWh. In another
hour the counters advance by 0.760 kWh and 3.237 kWh. Netting and
clipping yields 2.100 kWh, above the attainable 1.133–1.967 kWh.

Allowing overlapping directions at the primary rates leaves the
same compatible hours and the same 2,992 underestimates. The 126
net-first overestimates disappear, since the upper bound can use
the full nominal hour. With the wider 12 and 24 kW rates and
exclusive directions, all 15,048 hours fit. The net-first estimate
is below the range in 2,784 and above it in 127.

These are nominal-hour bounds conditional on assumed instantaneous
rates and the interpretation of the two directions. The hourly
publication selects the last counter reading in each resampling
bucket. It gives no precise time series inside the interval.
Actual grid export after curtailment, within-phase flow and the
physical device limits remain unverified. Acquisition of the Tallinn
grid-meter series could not start in the local execution environment
because DNS resolution failed. This test uses the already retained
CoSSMic households. [Tallinn data record](https://data.taltech.ee/records/6hayh-x0h25)

[Protocol](../../../../successors/metered-export-bounds-v1/protocol.json) ·
[Exact results](../../../../successors/metered-export-bounds-v1/results/study.json) ·
[Verification](metered-export-bounds-verification.json)
