# EN-03 mutual information budgets

This successor characterizes optimal finite forecasts at a Shannon information price and at a budget on mutual information. It preserves the 4 kW benchmark, the two possible futures, the hour-24 report, and both battery domains from the [all-prior study](../prior-accuracy-v1/README.md).

The [proof](reference.md) covers every prior, nonnegative price and legal information budget. The [numerical protocol](protocol.json) selects six priors, seven prices and nine entropy budget fractions. The [freeze](freeze.json) preceded the first complete numerical comparison. The [study](results/study.json) records feasible forecasts and global objective bounds. The [independent audit](results/audit.json) reconstructs the source policies and verifies the numerical inequalities with exact rational series.

This is a synthetic forecast design problem. It uses no new measurements or dispatch solves.
