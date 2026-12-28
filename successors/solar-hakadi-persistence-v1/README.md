# TalTech sizing with the recomputed Hakadi power floor

The [source study](../../../storage-density/successors/hakadi-persistence-power-v1/README.md)
supplies enclosures for terminal power and work at a finite set of
nominal voltage probes. This consumer checks the original count and
AC boundary requirements using pinned artifacts. The two resources
are monotone in opposite directions in both voltage and persistence.

For a complete persistence interval, work at its earlier endpoint
and power at its later endpoint give conservative resources. A
power-admissible voltage at or below a work-admissible voltage
therefore proves sufficiency across the interval. Use the other
duration endpoints to exclude one fewer string. The same argument
with requirement ratios bounds the best possible joint derating
across the whole interval. The fixed-duration optimization results
provide attained lower witnesses for the supremum.
