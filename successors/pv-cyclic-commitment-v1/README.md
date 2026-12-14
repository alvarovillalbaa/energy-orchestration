# Historical commitments with carried battery stock

The [cyclic resolution study](../pv-cyclic-resolution-v1/README.md)
finds the greatest deliverable fraction by selecting each day's
opening stock and fraction with the whole day supplied. This
successor commits one whole percentage before each day. Charge is
carried over observed contiguous midnights. A gap starts a new empty
segment. Both policies use the same targets and battery assumptions.
[TalTech inverter archive](https://data.taltech.ee/records/6hayh-x0h25)

For a known candidate fraction let `A(t)` be cumulative deliverable
stock change using maximum charge and mandatory discharge. With
capacity `C` and opening stock `x`, the greedy state while serving the
whole target is the smaller of `x+A(t)` and
`C+A(t)-max(A(s) for s<=t)`. The ordered drawdown must fit `C` and
the maximum discharge must fit the power limit. Replenishment requires
nonnegative final `A`, and the opening stock must be in the interval
from `-min A(t)` to `C + A(end) - max A(t)`. Charging only as needed
to meet the stock requirements computed backward from the opening
amount gives an exact equal-terminal trajectory. The forward replay
uses greedy charging and records any terminal surplus.

Every settled day supplies its complete tape for future historical
fits. Both policies use the opening stock they actually hold. Select
the greatest fraction historically allowing full service with
replenishment on at least 90% of the selected dates. The fixed-period
policy uses June; the rolling one uses the latest 14 complete dates.
An independent backward-required-stock audit reproduces the supported
historical days and certifies rejection of the next commitment level.
It also verifies the realized energy ledger and the hindsight
brackets with the observed opening stock.

The ten-second accounting model assumes feedback within each recorded
bin. Actual on-site latency, losses and battery controls remain open.

```sh
python3.12 -B -m unittest discover -s tests
python3.12 -B run.py replay --freeze-sha256 <recorded-pin>
python3.12 -B audit.py
```

[Protocol](protocol.json) · [Findings](../../docs/results/2026/11-25/pv-cyclic-commitment-findings.md) · [Verification](../../docs/results/2026/11-25/pv-cyclic-commitment-verification.json)
