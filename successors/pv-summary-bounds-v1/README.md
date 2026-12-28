# Cyclic photovoltaic service from compressed power records

Use the [EN-01 ten-second AC projection](../../../solar-capture/successors/pv-ten-second-ramps-v1/README.md)
and the [matched EN-03 schedule](../pv-cyclic-resolution-v1/README.md).
Compare retaining just the five-minute mean with retaining the mean,
minimum and maximum. Keep the same five-minute targets, daily stock
closure, converter gates and conversion losses.
[TalTech data](https://data.taltech.ee/records/6hayh-x0h25)

## Attainable ceiling and guaranteed floor

At a fixed target, the capped net stock increment is a nondecreasing
concave function of PV output. The constant generation profile achieves
the largest total increment in every block and minimizes its required
peak discharge. It also minimizes cyclic drawdown. Any other trace
has no higher increments on intervals formed by complete blocks,
and the constant profile takes its maximum drawdown on such an interval.
Thus the coarse optimum is the attainable ceiling for both summaries.

For the floor, concentrate each block's generation into as few slots
as possible above the lower bound. The resulting multiset is at the
box endpoints except for a possible remainder. It majorizes every
compatible allocation and minimizes the sum of concave increments.
For a prescribed selection of slots, putting the lowest multiset
values in that selection minimizes its increment. This follows by
first making the selected generation sum as small as possible and
then concentrating it there as well. The multiset also attains the
lowest possible single-slot output.

Any circular interval consists of full blocks and up to two partial
blocks. A partial block contributes its most negative attainable
sum by placing all negative increments together in the selected
positions. If both endpoints are in the same block, a short interval
takes just that negative part, and a wrap can include every other
block plus the same negative part. Blocks can be arranged independently
to attain the minimizing interval. The floor tests the smallest
daily replenishment, greatest deficit and greatest discharge power
against the fixed plant. Different traces may attain those three
worst cases. At a given trace the opening stock can be chosen to close
the day, as in the parent.

```sh
python3.12 -B -m unittest discover -s tests
python3.12 -B study.py replay --freeze-sha256 <recorded-pin>
python3.12 -B audit.py
```

[Protocol](protocol.json) · [Findings](../../docs/results/2026/11-26/pv-summary-bounds-findings.md) ·
[Verification](../../docs/results/2026/11-26/pv-summary-bounds-verification.json)
