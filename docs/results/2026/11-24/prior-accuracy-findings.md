# EN03 dispatch value at every prior and forecast accuracy

The largest import-savings difference at a common prior and Bayes
classification accuracy is **40.155 Wh** in the 4 kW benchmark.
It occurs at a **36.5522% cold prior** and **63.4478% accuracy**.
One forecast gives no savings. The other saves 40.155 Wh while
matching the accuracy of always predicting the warm future.
The earlier maximum at a 50% cold prior was 31.644 Wh.
[Exact maximum and witnesses](prior-accuracy-analysis.json)

The best channel at the maximum gives a pure warm report with
probability 26.8956%. The other report makes the two futures equally
likely. Those two outcomes change the import-optimal decision while
the expected share of correct Bayes classifications equals the
warm prior.

The table gives the maximum import savings at the majority baseline
and the widest same-accuracy range at each selected cold prior.
Values are rounded. Both battery domains give the same savings.

| Cold prior | Majority accuracy | Maximum at majority, Wh | Accuracy at widest range | Widest range, Wh |
| --- | --- | ---: | --- | ---: |
| 0.00 | 1.000000 | 0.000 | 1.000000 | 0.000 |
| 0.10 | 0.900000 | 11.364 | 0.900000 | 11.364 |
| 0.25 | 0.750000 | 28.410 | 0.750000 | 28.410 |
| 0.50 | 0.500000 | 0.000 | 0.711950 | 31.644 |
| 0.75 | 0.750000 | 0.000 | 0.855975 | 15.822 |
| 1.00 | 1.000000 | 0.000 | 1.000000 | 0.000 |

The lower and upper surfaces cover every legal prior and Bayes error.
The two extremes move all classification errors to opposite futures.
Continuously varying that allocation attains every intermediate gain.
For arbitrary finite report alphabets, grouping Bayes labels gives the
same lower bound. Refinement to posteriors 0, 1/2 and 1 gives the upper
bound, and a binary channel attains it for the accepted cost curves.
The result also gives the exact zero-savings boundary of the lower
surface and the accuracy of widest range at each prior.
[Derivation and scope](../../../../successors/prior-accuracy-v1/reference.md)

The independent audit reconstructs all 59 source intervals and
evaluates both surfaces at 37 vertices per battery. It checks 49
prior-slice conditions and 28 matched half-prior evaluations. Both
runtime replays match the original study and audit exactly.
Native regression retains 270 episodes and 25,920 decisions.
[Independent audit](../../../../successors/prior-accuracy-v1/results/audit.json) ·
[Portable evidence](prior-accuracy-portable.json)

The original 2 kW cold-branch infeasibility and warm-only marginals
retain their distinct roles. The benchmark uses authored probabilities
and a fixed hour-24 report. Measured forecast calibration, physical
service, and use in another dispatch system require separate evidence.
Storage Guard deferred a fresh export and installation.
[Verification](prior-accuracy-verification.json)
