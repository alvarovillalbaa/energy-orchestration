# Sharp import value at a given prior and Bayes accuracy

Keep the two authored hour-24 futures and 4 kW hard service, inventory
and terminal obligations. Let $p$ be the cold prior and $e$ the optimal
classification error under equal error costs. The complete domain is
$0\le e\le\min(p,1-p)$ and accuracy is $1-e$. Both endpoint support
costs agree with the endpoints of the full-support optimum $V(q)$.
The [accepted half-prior study](../forecast-channel-v1/reference.md)
and its audited parent provide the exact concave, piecewise affine
cost curves. The derivation uses a concave perspective of that curve
for joint report masses. [Boyd and Vandenberghe, section 3.2.6](https://www.stanford.edu/~boyd/cvxbook/bv_cvxbook.pdf)

## Binary bounds and intermediate gains

Group reports using their Bayes labels, assigning ties either way.
Let $b$ be the warm joint mass assigned the cold label. The grouped
warm and cold reports have warm/cold masses

$$
 ((1-p-b,\ e-b),\ (b,\ p-e+b)),\qquad 0\le b\le e .
$$

Every point in this segment is legal. The warm-labeled posterior
is at most $1/2$ because $e\le1-p$. The cold-labeled posterior is
at least $1/2$ because $e\le p$. Zero-mass reports contribute zero
cost and require no decision.

Each bend $t$ of the accepted $V$ is strictly below $1/2$, with
positive slope drop $c_t$. The cost gain relative to no report is
the sum of expected lower hinges minus their values at $p$. Affine
parts cancel by mass conservation. Only the warm-labeled report
can have a strictly positive lower hinge. Its unnormalized value is
the positive part of $t(1-p)-(1-t)e+(1-2t)b$. Thus gain is continuous
and nondecreasing in $b$, and both end values and every intervening
value are attained by binary reports:

$$
\begin{aligned}
G_{\min}(p,e)&=\sum_t c_t\left[(t(1-p)-(1-t)e)_+-(t-p)_+\right],\\
G_{\max}(p,e)&=\sum_t c_t\left[t(1-p-e)-(t-p)_+\right].
\end{aligned}
$$

The last posterior bend $t_{\max}$ gives the exact boundary of the
zero-minimum region. The minimum is zero if and only if
$e\ge\min(p,t_{\max}(1-p)/(1-t_{\max}))$. For $p<t_{\max}$, any
strict improvement in accuracy makes the contribution of that
last bend positive. For $p\ge t_{\max}$ the prior lower hinges
vanish, and every term vanishes exactly when the largest bend's
report term does.

## Finite alphabets

Grouping by Bayes label preserves total Bayes error. A grouped
policy is also available on the original reports, so grouping
can only reduce the gain. The minimum binary gain is consequently
the minimum over every finite alphabet. This is a direct decision
comparison by coarsening the experiment. [Goel and DeGroot (1979)](https://doi.org/10.1214/AOS%2F1176344790)

For the upper bound replace each report posterior by a mixture
of the two endpoints of its half-interval. Concavity of $V$ makes
expected cost weakly smaller. Both the mean posterior and the
mean of $\min(q,1-q)$ are preserved because that error function
is affine on each half. The resulting experiment uses posterior
values $0,1/2,1$ with probabilities $1-p-e,2e,p-e$. These weights
are nonnegative on the entire domain and correspond to a genuine
experiment with the specified prior.

In this benchmark $V$ is affine on $[1/2,1]$. Merge the reports
at $1/2$ and $1$ into one with unchanged cost. The result is exactly
the upper binary witness $b=e$. Hence the binary interval is the
entire attainable gain interval for finite alphabets. If each
half has a bend, the upper binary endpoint can lie strictly below
the refined finite-alphabet value. An authored control checks this
distinction.

## Where accuracy allows the most ambiguity

Subtract the two bounds to get

$$
 \Delta(p,e)=\sum_t c_t\min\{(1-2t)e,\ t(1-p-e)\}.
$$

At fixed $e$ every term is nonincreasing in $p$. The feasible
minimum prior is $p=e$. Substituting it leaves a continuous
piecewise affine function of $e$ with bends at the six original
$t$ values. Its largest value is one of those vertices or an
endpoint. At its unique interior maximizing bend, the corresponding
term decreases strictly as $p$ rises with $e$ fixed. This makes
the global maximizing prior/error pair unique. At this pair the
lower witness is uninformative. The upper witness gives a pure
warm report with probability $1-2p$, and a report with cold
posterior $1/2$ otherwise. The latter retains the same classification
accuracy as always predicting the warm future.

For a fixed $p<1$ write $u=e/(1-p)$. Then $\Delta/(1-p)$ is
a concave piecewise affine function of $u$ with bends at
$u=t/(1-t)$. Its unconstrained maximum $u_*$ and its entire
lower branch determine the most ambiguous error at each prior:
$e_*=\min\{p,1-p,u_*(1-p)\}$. The case $p=1$ is a single point.
The largest ambiguity and the zero-minimum boundary can both
be evaluated without a new dispatch solve.

## Exact coverage and applicability

The study derives the two surfaces from positive slope drops.
The audit independently rebuilds both accepted posterior envelopes
from the 59 intervals, then evaluates each report with affine
policy costs. The only interior changes in the two resulting
surfaces are on $p=t$ and $tp+(1-t)e=t$. Add the triangle edges
and the half-prior line. Intersections enumerate the vertices
of a closed arrangement whose cells have affine costs. Exact
vertex agreement certifies every cell. The old 13 half-prior
intervals are independently rejoined at their own cuts and the
new cuts. The battery cost difference remains affine in $p$,
so both gain surfaces agree and absolute costs may differ.

At 2 kW any positive cold mass retains its infeasibility proof
even when the report reveals the future. The continuous warm-only
marginal and the infeasible lattice warm-only marginal retain their
source roles. At 4 kW the probabilities and forecast laws are
authored. The result applies to this benchmark's expected import
and gives no measurement of real forecasts or service.

The parent curves and a scalar design calculation at the six
majority-edge bends were exposed before the local freeze. The
complete arrangement and independent audit were executed after
the freeze. [Protocol](protocol.json)
