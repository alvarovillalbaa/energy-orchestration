# A June-fitted solar profile recovers a small share of the timing gain

A history-only forecast with half-strength reshaping delivers
**161.270 Wh more** than the flat commitment at 4.62 kW. It improves
58 of 62 dates and recovers **3.90%** of the exact retrospective
timing gain. Total delivery rises by **0.0131%**. Every arm still
requests exactly the preceding window's energy in each of the
17,842 five-minute windows. The total requested energy is
1,258.277 kWh.
[TalTech source](https://data.taltech.ee/records/6hayh-x0h25) ·
[Study method](../../../../successors/pv-learned-window-shape-v1/README.md)

| Mode | Selected gain | Dates with gains | Share of exact available gain |
| --- | ---: | ---: | ---: |
| No stock | 852.409 Wh | 58 of 62 | 3.91% |
| 2.10 kW converter | 196.048 Wh | 53 of 62 | 2.88% |
| 4.62 kW converter | 161.270 Wh | 58 of 62 | 3.90% |

The model uses the preceding thirty generation samples. Fit the
parameters on 2,592 windows from June 16–24 and choose a policy on
1,726 windows from June 25–30. All three settings choose the
history-only forecast at half strength. The selection increases
validation delivery by 6.557 Wh at 4.62 kW. Its July delivery
gain at that limit is 91.884 Wh, and its August gain is 69.386 Wh.
Deleting any single date from the sum leaves at least 149.616 Wh
of the observed aggregate gain. This is a sensitivity of the sum
with the same modeled inventory history.
[Model and parameters](../../../../successors/pv-learned-window-shape-v1/results/model.json) ·
[Frozen choice before holdout scoring](../../../../successors/pv-learned-window-shape-v1/results/selection.json)

The six-group centered shape MAE is 87.053 W for the selected
model and 86.151 W for flat. The selected arm gains delivered
energy while increasing that average forecast error. At 4.62 kW
the full-strength history arm delivers 246.826 Wh above flat on
the evaluation dates. The June selection favored half strength,
which supplies the primary result. The clock-only and quiet-gated
shapes both deliver less than flat in each of the three settings.
[All fixed-arm outcomes](../../../../successors/pv-learned-window-shape-v1/results/study.json)

The comparison reuses a single measured inverter and the same
dates as the flat-schedule experiment. It assumes a flexible
within-window delivery contract, ideal local generation
measurements during dispatch, no standby losses and a modeled
battery with 346.5 Wh of deliverable stock and 81% round trip
efficiency. Each exact timing limit uses the realized generation
of the corresponding window. Independent sites, release latency
and measured converter behavior remain unverified.
[Exact timing proof](../../../../successors/pv-window-timing-oracle-v1/README.md) ·
[Verification](pv-learned-window-shape-verification.json)
