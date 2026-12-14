# Recharge margin under an opening-charge allowance

This study compares the fixed TalTech dispatch with the archive
terminal-power bounds for 83 Hakadi two-cell strings. The
[storage producer](../../../storage-density/successors/hakadi-charge-2c-offset-power-v1/README.md)
retains the voltage, quarter-current, bias and post-2C scope. This
consumer reads the producer study and verification as pinned JSON.
The prior dispatch record fixes AC charge power, charge conversion
efficiency, the 1 W terminal reserve and AC-deliverable stock.

The base target is the dispatch AC charge power multiplied by the
inherited efficiency. The reserve target adds 1 W on the terminal
side. An attained lower power at or above a target proves a matching
window in the archive model. An upper power below the target excludes
it. Intersecting brackets are retained as unresolved. The first
passing allowance refers to the registered allowance grid.

The join independently verifies power from the witness, cap and
quarter-current conditions and the actual opening-charge offset.
It preserves the producer's precision and below-screen outcomes.
The calculations compare the two archived recharge phases against a
fixed dispatch target. The AC conversion uses the assumed efficiency.
An installed series pack's synchronized charge trajectory and
deliverable stock require separate evidence.
