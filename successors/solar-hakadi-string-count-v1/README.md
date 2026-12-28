# Whole Hakadi strings for fixed and reoptimized TalTech export

The [fixed](../../../solar-capture/docs/results/2026/12-02/pv-slew-lossy-stock-findings.md)
and [reoptimized](../../../solar-capture/docs/results/2026/12-02/pv-slew-stock-reoptimization-findings.md)
TalTech schedules share the 1,015 W AC discharge requirement and
90% discharge efficiency. The reoptimized case permits at most
0.001 Wh less export per run than the fixed schedules. It provides
one lower and one witnessed sufficient AC-deliverable capacity.

The [EN-02 exchange](../../../storage-density/docs/results/2026/12-02/hakadi-series-window-findings.md)
supplies bounds on the minimum work of a reconstructed two-cell
string under independent ±25 mV cutoff offsets and up to 50 mAh
of initial charge advance of either cell. The analysis scales both
that worst work and the registered per-string power floor by an
integer number of identical parallel copies. Both quantities use
the same 90% conversion factor at the AC boundary.

For each fixed stock requirement and nominal cutoff, round the larger
of the energy and power ratios upward. Evaluate each side of the
nWh work enclosure to bound the minimum count. The lower count is
necessary within the imposed floor sizing rule. The upper count is
sufficient under that rule in the reconstructed model. A lower
certificate on PV capacity gives a necessary string count. It gives
no schedule at that capacity.

For a fixed count, the lowest power-admissible cutoff gives the
most work because the worst work decreases with cutoff across the
registered grid. The resulting stock threshold shows when removing
one more string could become possible. At each sufficient minimum
count the report also maximizes the common fractional derating of
work and power that both constraints can tolerate. This is a
sensitivity of the screen and supplies no unit reliability or
component-tolerance claim.

The audit verifies failures at one fewer string by direct
multiplication. It independently searches all power-admissible
cutoffs for each count. The model assumes additive work and power
with even current sharing. Actual charge acceptance, converter
voltages, balancing, dynamic duty, thermal coupling and aging
remain outside the comparison.
