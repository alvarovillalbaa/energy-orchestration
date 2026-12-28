# EN-03 dispatch under mutual-information budgets

With equiprobable futures, **0.1 bits about the future saves 33.338 Wh** of expected import at best. A quarter bit saves 61.237 Wh, and complete revelation saves 122.449 Wh. The least information needed to recover half the complete-revelation saving is between **0.249915 and 0.249932 bits**, rounded outward. The lower endpoint comes from a global price bound. The upper endpoint comes from a feasible mixture of two archived channels that attains the target. [Numerical certificates](../../../../successors/information-budget-v1/results/study.json) · [Threshold and conversion](information-budget-analysis.json)

| Mutual information cap at equal priors (bits) | Maximum expected import avoided (Wh) |
| ---: | ---: |
| 0 | 0.000 |
| 0.01 | 4.972 |
| 0.05 | 19.845 |
| 0.10 | 33.338 |
| 0.25 | 61.237 |
| 0.50 | 91.024 |
| 0.75 | 110.647 |
| 0.90 | 118.828 |
| 1.00 | 122.449 |

The construction characterizes every prior, information price and feasible budget in the 4 kW model. The upper envelope of seven lines gives the minimum priced import. Two posteriors suffice at any price and three suffice at an exact budget optimum. The two battery domains have identical savings because their costs differ only by an affine term in the posterior. Full savings require full prior entropy because the accepted cost curve has strictly positive loss above the perfectly informed benchmark at every interior posterior. [Derivation](../../../../successors/information-budget-v1/reference.md)

The study also gives an exact criterion for when buying forecast information cannot reduce priced import. At one kWh of equivalent import per nat, the optimum at the half prior uses no report. At the 36.5522% cold prior, which lies on a dispatch-policy boundary, the certificate still shows positive net value. At any policy boundary in this model, some finite forecast improves priced import for every finite positive price. At a prior within a single policy interval, a sufficiently high price rules it out. The price measures an authored trade-off rather than an observed cost of a forecast. [Price and capacity comparisons](information-budget-analysis.json)

The corrected audit checked all 59 inherited posterior intervals, 42 prices and 54 budget roles. It proved 13 instances where buying information is suboptimal, and the largest numerical objective bracket was below 4 × 10⁻¹⁶ kWh. The first independent upper bound exceeded one reported information bound by about 3.55 × 10⁻³⁵ nat. The precision correction certifies the original numerical results and preserves the first refusal and all proposals. Both runtimes reproduced the original study and revised audit. The original frozen README's audit link refers to the phase that refused. [First refusal](information-budget-first.json) · [Arithmetic correction](../../../../successors/information-budget-v1.0.1/deviation.md) · [Corrected audit](../../../../successors/information-budget-v1.0.1/results/audit.json)

This is a synthetic two-future result at 4 kW. It adds no new dispatch solve or measurement. Positive cold mass at 2 kW still has the accepted infeasibility proof. Empirical information content, forecast calibration, physical service and transfer remain open. [Verification](information-budget-verification.json)
