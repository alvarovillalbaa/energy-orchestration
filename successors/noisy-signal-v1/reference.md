# Imperfect signals and support-sensitive service constraints

The earlier EN03two-branch tree supplies the plant,energy accounting and suffix
proofs. The new object is a fully authored binary observation at hour0.
With equal priors and symmetric correctness rho,the two posterior cold weights
are rho and1-rho and each signal has marginal1/2. No empirical probability or
forecast-quality statement follows from these assumptions.

For the fixed set Fof policies feasible in both futures,each policy supplies
the affine cost L_pi(p)=p*Jcold+(1-p)*Jwarm. Their minimum Vis concave.
Exact oracle values at a,b therefore give a chord below Vthroughout[a,b].
Each feasible L_pi bounds Vabove everywhere. Partition at all oracle points
and pairwise line intersections. On each resulting interval,the chord and
selected minimum policy line are affine;their endpoint differences bound the
gap on the entire interval. A zero gap proves the value there exactly.
This argument requires neither a smooth policy map nor a new numerical solver.

Under the binary channel,expected import for imperfect rhois
(V(rho)+V(1-rho))/2. Symmetry and concavity make this nonincreasing on
[1/2,1)when all branch-support constraints remain fixed. This follows directly
by comparing secant slopes;no empirical forecasting claim follows. A more
accurate signal can be ignored or independently garbled as a decision-theory
interpretation of the same monotonicity.

At rho=1,the actual wrong-label branches have zero mass. Their service
constraints are absent. The separately feasible branchwise oracle costs
therefore define this endpoint. By contrast,V(0),V(1)retain both support
constraints as mathematical limits of the fixed full-support optimization.
The limit of expected import as rhoapproaches1is(V(0)+V(1))/2;it can exceed
the literal perfect-signal cost. Report that support jump rather than silently
changing a zero objective weight into a missing feasibility constraint.

[Blackwell's original comparison paper](https://doi.org/10.1214/aoms/1177729032)
and the [author-hosted later treatment](https://www.econ2.jhu.edu/people/karni/21-12-21_blackwells_theorem.pdf)
are related decision-theory context. Search excerpts were inspected on2026-11-20;
the publisher view exposed only an iframe,and no full-paper reading or
reproduction is claimed. The scalar bounds and endpoint distinction above are
derived explicitly here,not attributed as new theory.

All global claims remain conditional on known complete synthetic support,
the finite thermal graph and the source battery domain. At2kWa positive cold
branch is already infeasible even to its oracle. That prevents an all-support
policy but does not make the warm continuous marginal infeasible. No physical
comfort guarantee,real equipment policy or energy-saving prediction is issued.
