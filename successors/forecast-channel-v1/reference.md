# Value of a forecast at fixed classification accuracy

Use the accepted hour-24 information problem at 4 kW. Let `p` be the cold
prior and `V(p)` the exact import optimum when both branches must remain
feasible. The parent gives a continuous concave piecewise affine `V` for each
battery domain. At 4 kW, the separately bound single-branch optima equal
`V(0)` and `V(1)` individually. This equality is checked from their exact
rationals. It allows this study to use the same curve on every face of the
likelihood triangle, even when a report rules out one branch completely.
A report with zero total mass has a zero contribution and needs no policy.

For report `y` with joint warm/cold masses `(w_y,c_y)`, the conditional
contribution to expected import is

```
R(w_y,c_y) = (w_y+c_y)*V(c_y/(w_y+c_y)),   R(0,0)=0.
E = sum_y R(w_y,c_y),   G = V(p)-E.
```

If `V` is the minimum of affine functions `I_i+S_i*p`, then `R` is the
minimum of `I_i*(w_y+c_y)+S_i*c_y`. This is also the concave perspective
formula. The original feasibility assumptions still govern the choice of
each policy. Policy representatives already attain the posterior optimum.
[Boyd and Vandenberghe, section 3.2.6](https://web.stanford.edu/~boyd/cvxbook/bv_cvxbook.pdf)

## The complete binary likelihood triangle

For the benchmark prior `p=1/2`, orient binary labels so `alpha>=beta`.
Here `alpha=P(report cold|cold)`, `beta=P(report cold|warm)`, `d=alpha-beta`
and `b=beta`. Then `0<=d<=1`, `0<=b<=1-d` and optimal classification
accuracy under equal class weights is `(1+d)/2`. The familiar symmetric
channel has `b=(1-d)/2`. At the left or right endpoint of the `b` interval,
one report identifies a branch with certainty, while the other can be mixed.

Let `t_j` be the interior breakpoints of `V`, with positive slope drops
`c_j`. Subtract those drops times `(p-t_j)_+` from the first affine line to
recover `V`. The affine parts cancel in `G` by conservation of total and
cold mass. The high posterior is at least `1/2` and the low posterior is
at most `1/2`, whenever the reports occur. The gain is a sum of hinges.

```
For t_j < 1/2: c_j * max(0, (2*t_j-1+(1-t_j)*d+(1-2*t_j)*b)/2).
For t_j >= 1/2: c_j * max(0, ((1-t_j)*d+(1-2*t_j)*b)/2).
```

For a breakpoint below `1/2`, the expected shortfall below `t_j` determines
the gap. For one above, only the expected excess above `t_j` contributes.
These formulas also cover an absent report by using unnormalized masses.

For fixed `d`, `G` is convex and piecewise affine in `b`. The largest gain
attains one of the endpoints. The smallest attains an endpoint or an active
hinge zero. Every such position is affine in `d`. Insert both interval
boundaries, the symmetric path and all hinge-zero paths into an arrangement.
Their crossings divide `[0,1]` into intervals with fixed membership and
hinge signs on every path. Gain on each legal path is affine there. Add
crossings of the candidate gains to identify exact smallest and largest
gain functions. Choose one attaining likelihood per bound. Closed interval
endpoints carry continuous values even if the selected likelihood jumps.
Every maximum spread of gains or of the two symmetric gaps reduces to the
vertices of that one dimensional cover.

The audit works from the posterior affine lines using joint masses. It
derives candidate events from equality of report-policy costs and checks
the whole cover via endpoint equalities and affine domination. Its
finite check certifies a continuous range because it splits at every
relevant line crossing and feasibility boundary.

## Finite reports at the same accuracy

For any finite alphabet with conditional report laws `Q_c`, `Q_w`, put
`d=(1/2)*sum_y |Q_c(y)-Q_w(y)|`. At a half prior, the best classifier assigns
each report to the branch with larger conditional mass. Its accuracy is
`(1+d)/2`. Grouping reports by the classifier label preserves `d` and gives
a binary channel that the original experiment can simulate. Observing the
original report can always reproduce the grouped policy, so the minimum
gain over binary channels is also the sharp minimum over all finite
alphabets at that accuracy.

The overlap `min(Q_c,Q_w)` has mass `1-d` in both branches. Consider a
three-report experiment that independently reveals the true branch with
probability `d` and sends an erasure otherwise. From an erasure sample the
normalized common part. From a revealed branch sample its normalized
nonnegative residual after subtracting the overlap. This exactly simulates
the original conditional laws. Omit a zero-weight draw at `d=0` or `1`.
The erasure experiment therefore attains the sharp upper gain among all
finite alphabets at fixed `d`, equal to `d` times the full-information
gain. This argument uses attainable report-dependent policies and the
source per-report service rule. It is an explicit simulation of the kind
studied in comparisons of statistical experiments.
[Goel and DeGroot (1979)](https://doi.org/10.1214/AOS%2F1176344790)

The two battery posterior curves differ by `A+B*p` on the complete
interval. For any finite channel and any prior, mass conservation makes
their expected import difference `A+B*p`, independent of the channel.
Their information gains therefore coincide. The individual endpoint checks
extend this identity to channels that reveal a branch exactly. This is a
derived identity of the fixed benchmark. The two feasible sets can differ.

At 2 kW any positive cold mass requires service in a branch with an
accepted infeasibility proof even under perfect information. At a warm-only
prior, the continuous marginal retains its accepted optimum and the lattice
marginal remains infeasible. Forecast probabilities are authored. Physical
service, forecast skill and native or consumer admission remain unverified.
