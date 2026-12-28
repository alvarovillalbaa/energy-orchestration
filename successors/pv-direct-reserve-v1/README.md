# Direct reserve budgets for five-minute PV firming

This EN-03 study consumes the versioned AC projection and fitted
constant-rate band from [EN-01](../../../solar-capture/successors/pv-causal-bands-v1/README.md)
by digest. The input contains ten-second aggregate power means of a
residential inverter. The comparison replaces each five-minute target
with a schedule that holds the last completed mean. Use the exact
producer windows, June 16–30 for calibration and July–August for scores.
June 1–15 is retained in the coverage ledger. The EN-01 band also uses
the original development/calibration pair. All methods assume an
authored 4,620 W ceiling. [TalTech dataset, CC BY 4.0](https://doi.org/10.48726/6hayh-x0h25).

For a given window, subtract the constant schedule from each recorded
mean. Positive mismatches give the required charge power at the bus
and negative ones give discharge power. The largest in each direction
is necessary and sufficient for the power stages in this bin-average
model. At 90% one-way efficiency, the resulting per-bin stock changes
are summed starting at zero. The negative minimum prefix is the
minimum starting inventory. The maximum prefix is the extra capacity
needed above the starting inventory. The prefixes include zero.
These four quantities suffice for exact service with no spill and a
free terminal inventory. The two stock quantities sum to the required
usable energy capacity of the modeled battery, provided its starting
state can be positioned accordingly.

One baseline propagates the pointwise bounds of the EN-01 constant-rate
band. From each lower endpoint derive the most negative stock change,
and from each upper endpoint derive the most positive. Because the
band surrounds persistence, summing those changes through each
window bounds the two inventory requirements. Each bound is
attainable under the rectangular band. This can admit extreme
sequences at every bin. The alternative directly fits rectangular
budgets for the four realized reserve quantities.

Use the ceiling rank at 90% of one plus 15 whole calibration days,
which selects the maximum. A coordinatewise maximum is the smallest
rectangle covering every calibration window. Fit one pooled
rectangle and one for each inherited history class. History range at
least 210 W is variable. Other windows are quiet generating or quiet
low according to whether the anchor is at least 210 W. An absent
calibration class uses the pooled rectangle. Clip both direct
budgets to the exact power and energy restrictions implied by the
common 4,620 W scenario and the same anchor. A window outside the
cap is uncovered.

The primary test uses the median total reserved stock in active
windows and day-level joint coverage of all four requirements.
Active means at least one observed target mean of 210 W or more.
Separately count where sizing initial inventory from the terminal
change alone would miss an earlier deficit. The model uses a new
independent initial stock every five minutes and records misses
against the finite reserve budgets. It leaves actual converter
response, sub-bin transients, replenishment and site transfer open.

```sh
python3.12 -B run.py replay --freeze-sha256 <digest-from-verification>
```
