# Does quarter-hour solar averaging change the battery design?

The [parent sizing calculation](../thermal-pv-battery-sizing-v1/README.md)
applies converter limits and efficiency after averaging PV over a quarter.
Here the same 225 two-day treatment windows at each of the two baseline
caps use the ordered 10-second readings from the EN-01 power projection.
The authored EN-05 demand and modeled wind stay constant within each
quarter. No native sample is filled in. Preserve the 95 observed quarter
positions of complete dates and use zero guaranteed PV in the last quarter.
[TalTech PV archive](https://data.taltech.ee/records/6hayh-x0h25)

Hold the converter at 3 kW in both directions, with separate efficiencies
of 90%. Check mandatory discharge power on every native sample. Compute the
maximum battery stock increment on each sample using the same curtailment
rule as the parent. The increment is a concave function of surplus power.
Its within-quarter mean can therefore fall below the increment computed
from mean surplus. Compare two ways of placing those same energy increments
on the stock axis.

- Sum the native increments and enforce energy bounds at quarter boundaries.
  This retains conversion and saturation but discards within-quarter ordering.
- Apply the same increments in recorded order and enforce the bounds every
  ten seconds. This exposes any additional intra-quarter dip.

For an exact energy sequence with cumulative increments `P`, its minimum
opening is the greater of 1 kWh and `-min(P)`. Capacity must cover the
maximum drawdown and the chosen opening plus `max(P)-P[end]`. A negative
total leaves the opening unrecoverable at any capacity. The calculation
keeps exact integer increments over a common denominator. The audit uses
the equivalent backward minimum-reserve recurrence and an independent
reader. Each representation uses the same data and fully retained census.

This is a temporal-resolution comparison for fixed net demand within the
quarter. The PV record and the heating scenarios have independent clocks.
The result leaves sub-ten-second power, metrology and field service open.
