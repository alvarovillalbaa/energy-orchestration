# Import savings at a price or budget for information

The accepted 4 kW import curve V is the minimum of seven affine policy costs. Write a and b for the imports of each policy in the warm and cold futures, with cold posterior q. Subtracting the respective singleton optima from every policy subtracts an affine function of q. All channels with prior p have mean posterior p, so this normalization preserves every gain, including the gain after subtracting the information price. The normalized policy pairs are exactly the same for both battery domains. Source policies and endpoint support come from the [previous audited study](../prior-accuracy-v1/reference.md).

Let H(q) be binary entropy with natural logs and continuous endpoints. For a finite experiment with report weights w and posteriors q, Bayes plausibility is sum w = 1 and sum w q = p. This is sufficient since the joint masses are w(1−q), wq and define the conditional channel. Mutual information is I = H(p) − sum w H(q). The problem is a single-letter rate–distortion problem with retained dispatch actions as reconstructions, or equivalently a Shannon-cost choice problem. [Shannon (1959)](https://gwern.net/doc/cs/algorithm/information/1959-shannon.pdf) · [Matějka and McKay (2015)](https://pubs.aeaweb.org/doi/10.1257/aer.20130047)

## Exact construction at a price

At price λ>0, minimize expected import plus λI. Let F(q)=V(q)−λH(q). The minimum is λH(p) plus the lower convex envelope of F at p. At an interior prior take a supporting line of slope s. Its highest admissible intercept is

    m(s) = min over (a,b) of [−λ ln(exp(−a/λ) + exp((s−b)/λ))].

For one policy this follows by explicitly minimizing the strictly convex expression a+(b−a−s)q−λH(q) in q. A policy attaining the minimum in m(s) has its contact posterior at

    q = z exp(−b/λ) / [exp(−a/λ) + z exp(−b/λ)],   z = exp(s/λ).

Thus the supporting policies maximize A+Bz over seven lines at z>0, where A=exp(−a/λ) and B=exp(−b/λ). If p equals a contact posterior, a single report attains the bound. If p lies between contacts, mix the two bracketing posteriors with weights giving mean p. As s varies, continuous single-policy contacts and mixtures at switches cover the whole prior interval. The construction also covers multiple ties by taking the extreme contacts. Degenerate priors have zero entropy and gain. At λ=0 full revelation maximizes gains.

For explicit pair enumeration let policy i have lower warm cost a_i and higher cold cost b_i than policy j. Let u=exp(−(a_j−a_i)/λ) and v=exp(−(b_i−b_j)/λ). Solving equality of the two lines gives X=(1−u)/(1−v), contacts vX/(1+vX) and X/(u+X), and slope b_j−a_i+λ ln X. The formula is used at any positive intersection that supports the envelope. Enumerating all 21 pairs and the single uninformative experiment includes an optimal channel for every p and λ. Every included pair with mean p defines a feasible report law, including any pair whose intersection is inactive. The numeric verifier uses direct worst-policy dual bounds at rational slopes.

## Exact acquisition condition

At a prior p, take a policy i attaining V(p). The uninformative forecast is optimal if and only if, for every j,

    (1−p) exp((a_i−a_j)/λ) + p exp((b_i−b_j)/λ) ≤ 1.

Indeed its only candidate supporting slope for policy i is the derivative of a_i+(b_i−a_i)q−λH(q) at p. Equivalently the minimum over q of each rival's cost difference plus λ times binary relative entropy from p is the negative price times the log of the displayed sum. Strict inequalities for all rival policies imply that only posterior p is optimal. At an accepted posterior bend the two distinct policies tie in expected import, so strict Jensen implies a violating sum for every finite positive price. Away from a bend a unique policy minimizes at the prior. Its expected cost differences give negative derivatives of the competing sums at inverse price zero, yielding exact inaction for sufficiently high prices. This contrast concerns authored forecast designs.

## Exact budget characterization

For cap B between zero and H(p), let W(λ) be the priced minimum. The best gross saving is

    V(p) − sup over λ≥0 of [W(λ) − λB].

The feasible pairs (I, expected import) form a compact convex set at fixed p. It is a section and projection of the convex hull of the continuous curve (q, H(q), V(q)). A state-independent choice between report experiments, with its choice retained in the report, gives the convex combination. Separation or a supporting slope of the budget value curve gives the formula at every interior B. At B=0 only posterior p is feasible. At full entropy the endpoints attain the two singleton optima. The normalized loss is strictly positive at every interior q, so full oracle savings require full entropy. Mixing toward the fully informative channel makes savings strictly increase before this endpoint, hence a supporting price at an interior budget can be taken strictly positive.

At a positive supporting price, every posterior of an optimal experiment is a contact of the same supporting line. Prescribing the mean and the entropy gives two coordinates in the convex hull of this contact set. Carathéodory's theorem gives an attaining experiment on at most three contacts. For priced rather than capped optimization, prescribing the mean alone needs at most two. Archived numerical witnesses may mix two proposed binary laws and carry up to four distinct posteriors. Their exact capacity feasibility and small optimality gaps are certified separately.

## Numerical enclosures

The local capture searches for prices and posteriors with floating arithmetic, rounds proposals to rational values and stores them for replay. Each candidate is converted into an exact joint law. An interior capacity witness mixes laws using an upper entropy bound, ensuring it consumes less than the allowed budget. From any rational slope the global lower bound on priced import is s p + m(s) + λH(p). For a cap B subtract λB from this bound. Absolute import for each battery is restored through its affine offset. The witness supplies a lower bound on savings, and the dual supplies a global upper bound.

Primary magnitudes are bounded using documented correctly rounded Decimal logarithms and exponentials, directed input rounding and outward rounding. The independent calculation uses a reduced alternating exponential series with a remainder bracket and a logarithm power series with a geometric tail bound. Both reconstruct the same source roles and accepted cost curves. The audit uses neither the floating proposals algorithm nor the primary arithmetic. [Python Decimal elementary functions](https://docs.python.org/3.11/library/decimal.html)

All results are conditional on fixed 4 kW support, the accepted service model and mathematical report laws. At 2 kW, positive cold probability still implies the inherited infeasibility, including under perfect information. The previous warm-only endpoint retains its own disposition. No forecast accuracy, physical dispatch service or operating authority is measured.
