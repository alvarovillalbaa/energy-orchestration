# Reserve battery energy below the daily peak already incurred

The modified rule uses the higher of its ordinary threshold and the
largest controlled import already measured today. Once a day's peak
has occurred, discharging below it spends stored energy without
lowering that peak. The study measures how much that accounting
change improves three threshold rules on the same household
records and batteries.
[Frozen protocol](protocol.json) ·
[Earlier overnight study](../metered-overnight-v1.0.1/README.md) ·
[Source release](https://data.open-power-system-data.org/household_data/2020-04-15)

## Dominance on a shared threshold sequence

Let a one-hour interval have uncontrolled import `n ≥ 0`, battery
stock `x`, discharge efficiency `η`, rate limit `P`, and
ordinary nonnegative target `θ`. The discharge toward the target is
`min(P, ηx, max(0, n − θ))`. The remaining stock is
`max(0, x − min(P, max(0, n − θ)) / η)`, which is nondecreasing
in stock and target. On surplus hours, both rules use the same
charge limit and saturate at the same capacity.

Taking `C` as the controlled peak so far, updating that peak after
this step gives
`max(C, n − P, n − ηx, min(n, θ))`. Applying a target of
`max(θ, C)` leaves that expression unchanged. The modified
rule can start each step with more stock and a no-higher daily peak
than the original. The stock update preserves the stock ordering
and the peak expression preserves the peak ordering. Both use the
same ordinary target computed from uncontrolled data. Both begin
empty, reset the daily peak at midnight and retain their stock.
Induction covers all later intervals and all positive-peak day
targets under the registered hourly battery and net-import model.

This comparison uses each hour's net flow as an ideal available
signal. It evaluates hourly net import and retained storage.

Replay from this directory with Python 3.11 or 3.12.

```sh
python3 -B run.py replay --freeze-sha256 "$(shasum -a 256 freeze.json | cut -d ' ' -f 1)"
```
