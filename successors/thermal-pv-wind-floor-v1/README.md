# Wind availability needed for service without solar

The [no-preview comparison](../thermal-pv-no-preview-v1/README.md)
guarantees service for nonnegative solar while retaining the authored
wind profile. This study asks how far wind may fall before that same
guarantee fails at each of the three inherited grid caps. A wind
retention fraction is a slotwise floor relative to the authored
trace. Both the thermal-service commands and battery limits stay
fixed for every inherited path.

At wind floor `r`, the maximum battery increment at fixed cap `C`
uses surplus `C − (load − r × wind)`. Convert a deficit using the
discharge efficiency. Convert positive surplus using the charge
efficiency and limit it at the converter's charge power. Clip the
resulting stock above at capacity. This maximum-stock trajectory
determines feasibility because it dominates every alternative
trajectory from the same opening stock. Net load and increment
are held inside each quarter, so stock is monotone within it
until it reaches the capacity limit.

Every increment is monotone and piecewise affine in `r`.
Discharge power supplies an explicit lower bound on `r`.
If the stock trajectory fails, take the interval from the opening
or from its most recent full stock to the failing point. Starting
from the largest possible stock at the interval start gives a
necessary affine energy inequality between consecutive charge and
discharge breakpoints. Solve that cut exactly and advance to its
root. The last active cut supplies a lower certificate and the
attaining trajectory proves sufficiency. At a positive interior
threshold, the selected binding cut improves strictly from the
left. A failure at full wind certifies absence of a threshold in
the registered range.

With zero solar and the floor wind, the worst case itself belongs
to the allowed family. A stock reserve computed backwards on that
trajectory guarantees causally feasible service for larger wind
and nonnegative solar. Surplus is curtailable. The independent
audit reconstructs the load and wind series, checks the binding
cuts and verifies the backward reserve at every attained floor.

For comparison, changing every quarter's gross demand by a
constant has the same effect on stock and discharge constraints
as making the opposite change to grid capacity. The difference
between any retained cap and the positive stress minimum is the
additional constant load that can be guaranteed when the difference
is nonnegative. A negative difference is the cap shortfall at the
registered loads. These are deterministic margins conditional on
the source paths and modeled battery limits.
