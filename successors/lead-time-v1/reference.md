# Perfect announcement lead time

The physical tree and all coefficients are the accepted
[shared-prefix model](../shared-prefix-dispatch-v1/reference.md). Only the
announcement time changes. An announcement at hour r precedes that hour's
action and identifies the entire known suffix. Until r, both branches execute
the same controls and carry identical stocks. Physical forcing stays identical
until hour24 regardless of the announcement.

Let V_b,r(s,e) be the accepted branchwise optimal continuation at hour r.
The pre-announcement terminal is M_r=(V_c,r+V_w,r)/2, defined only where both
values are finite. Bellman minimization over the first r mild hours gives E_r.
At r=0 there is no common action; at r=24 this is the prior causal experiment.
After observing the signal the optimizer follows the selected branchwise
continuation. Battery and thermal state are carried at r and24 without reset.
This construction is optimal: any admissible policy's continuation is bounded
below by V_b,r; the finite piecewise-affine/lattice minima and attaining paths
realize that bound. It does not average infeasible branches as zero cost.

The policy class for an earlier signal contains the class for a later signal:
the controller can ignore early information until the later time. Hence
E_0<=E_1<=...<=E_24. The remaining perfect information value at r is E_r-E_0;
the benefit relative to natural hour24 identification is E_24-E_r. Adjacent
differences retain both zero and positive values. At2kW, the accepted cold
branch perfect-information root is infeasible, which rules out an all-branch
policy for every signal time even though the warm branch may be feasible.

For general context, the original [Avriel and Williams paper, abstract
inspected](https://pubsonline.informs.org/doi/10.1287/opre.18.5.947) treats
perfect information as a hypothetical bound on the benefit of information.
The finite-tree recurrence and inclusion argument above are derived here;
the paper supplies context rather than numerical validation.

The primary reuses the accepted exact battery kernel. The audit uses the
separate direct polygon backend and independent lattice recurrence. Both
share rational arithmetic, plant assumptions and serialization. Compact paths
store all49 thermal stocks,48 edges and193 battery stocks. Actions are rebuilt
with the shared source constructor and then independently checked against
exact bus equations and power limits; all48 thermal hours are recomputed with
native replay and the inherited private70digit Decimal checker. This is
conditional mathematical evidence, with no new forecast or physical data.
