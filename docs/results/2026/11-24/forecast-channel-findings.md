# EN03 import value can differ at equal forecast accuracy

At **71.1950% classification accuracy**, two binary forecasts give gains of
about **20.262 Wh and 51.906 Wh** relative to operating with no report. Their
**31.644 Wh** difference is the largest possible over all accuracies and all
binary channels in the accepted 4 kW, half-prior benchmark. At the same
accuracy a symmetric error pattern gives 35.539 Wh. The greatest gain lost by
restricting to symmetric errors is 20.078 Wh, at 63.4478% accuracy.
[Exact study](../../../../successors/forecast-channel-v1/results/study.json)

The table shows import avoided relative to the uninformative forecast in Wh,
rounded to three decimals. Both battery models have the same gains.

| Accuracy | Least binary gain | Symmetric gain | Greatest binary gain |
| --- | --- | --- | --- |
| 50% | 0.000 | 0.000 | 0.000 |
| 55% | 0.000 | 1.260 | 12.245 |
| 60% | 2.811 | 6.482 | 24.490 |
| 70% | 17.433 | 31.934 | 48.980 |
| 80% | 50.742 | 62.105 | 73.469 |
| 90% | 86.595 | 92.277 | 97.959 |
| 100% | 122.449 | 122.449 | 122.449 |

Write `d=2*accuracy-1`, `alpha=P(report cold|cold)` and
`beta=P(report cold|warm)`. An attaining best channel at every accuracy has
`alpha=1, beta=1-d`, so a warm report certifies the warm branch. An attaining
worst channel has `alpha=d, beta=0`. The optimum of the accepted import problem
changes slope only at cold posteriors below one half. The gain formula therefore
has only hinges associated with lower posteriors. At fixed `d` every hinge is
nondecreasing in `beta`. The best binary channel reaches the general finite
alphabet gain limit `d*Gperfect` on the entire accuracy interval. The least
gain is zero through roughly 55.0914% accuracy, where this channel's low
posterior first reaches the nearest slope change.
[Derivation](../../../../successors/forecast-channel-v1/reference.md)

Grouping a finite alphabet by its optimal classification labels preserves
accuracy and can only reduce information value. A binary channel therefore
attains the least gain among all finite report alphabets. An erasure experiment
that reveals the branch with probability `d` attains the greatest. The
benchmark's binary maximum exactly matches that upper bound. The affine
difference between battery cost curves also makes the gains equal for any prior
and finite channel under this same 4 kW support. At the half prior the lattice
imports about 0.324978 kWh more in absolute terms for every channel. Individual
warm and cold endpoint costs match their respective singleton oracles, so the
formula applies when one report certifies a branch. At 2 kW positive cold
probability still gives infeasibility, including under exact revelation.

The initial study and audit and four later phase replays match canonical bytes.
The study uses exact rational hinges. The audit uses joint-mass costs for each
report and checks 506 event endpoints per battery across 13 closed intervals.
The four singleton optima and the previous symmetric roles are reconciled.
Eight authored controls per interpreter and eight altered-report refusals pass.
Three derived FND records pass with twelve structured envelope refusals. Native
regression retains thirteen tests per interpreter and 270 episodes with 25,920
decisions. The 59 original cover intervals and their global dispatch proofs are
accepted premises. The new study adds a likelihood transformation without
running the dispatch optimizer again. Forecast skill and physical service
remain unverified. [Audit](../../../../successors/forecast-channel-v1/results/audit.json) ·
[Portable evidence](forecast-channel-portable.json) · [Verification](forecast-channel-verification.json)
