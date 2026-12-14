# Joint thermal-store and site-battery dispatch v1

Recorded locally on 2026-11-17. The first registered comparison processed all
12 rows: eight preserve full integrated service and four are infeasible on the
declared finite graph. There were no execution-error conditions. Three of four
eligible pairs import less electricity under joint optimization; one ties.
The warm 2 kW case trades that saving for a higher event peak and hypothetical
cost objective. All results are exploratory outcomes of three reused invented
worlds, with zero new measurements or independent confirmatory units.

| Forcing | Grid cap, kW | Coordinate import, kWh | Joint import, kWh | Reduction, kWh | Necessary-bound violations |
|---|---:|---:|---:|---:|---:|
| Mild | 4 | 52.403752 | 51.466449 | 0.937303 | 0 |
| Mild | 2 | Infeasible graph | Infeasible graph | Unavailable | 0 |
| Cold | 4 | 93.011471 | 93.011471 | 0 | 0 |
| Cold | 2 | Infeasible graph | Infeasible graph | Unavailable | 54 |
| Warm | 4 | 33.821189 | 33.442033 | 0.379156 | 0 |
| Warm | 2 | 33.760088 | 33.442033 | 0.318055 | 0 |

The objective is 48-hour imported electrical energy in both arms, with full
electrical delivery, fixed 20°C useful heat and matched terminal stocks as hard
constraints. The complete joint reachability seed is chosen without energy
ranking. Both arms receive that same feasible seed when one exists. One
coordinate sweep optimizes thermal states while holding the entire battery path,
then battery states while holding the entire resulting thermal path. Joint
dynamic programming searches both. Weak joint dominance follows from inclusion
of the coordinate solution in the joint search; it is not an empirical discovery
or evidence of an arm-relative feasibility benefit.

The hourly graph has seven thermal-store states, nine battery states and four
quarter-hour battery moves per thermal edge. Exact `Fraction` sums compare the
stored binary64 import weights. This establishes optimality on the declared
finite weighted graph. It does not establish a continuous-plant optimum. Both
arms know the complete authored forcing; neither is a tested causal forecast
controller. There is no midnight stock reset.

EN04 exported all 7,056 state-pair attempts, including 1,660 refusals. EN05
independently reconstructed the complete matrix before EN03 admission. This
consumer verifies explicit raw/canonical input seals, source contracts, units,
identity, causal availability and all selected edges. Execution retains native
proposals, actual actions, rejections, fallbacks and partial ledgers on errors.
Across valid rows, 1,536 native quarter-hours and 384 carried thermal hours were
executed. The four infeasible rows retain their missing scores and 768
unexecuted scheduled slots; they contribute no paired energy estimate.

Necessary optimistic energy bounds cover all 1,176 contiguous hour windows per
condition. They allow maximum renewable/grid supply, favorable COP and boundary
inventory credits, while ignoring auxiliaries, standing loss and power timing.
The cold 2 kW contradictions therefore support an energy obstruction conditional
on this fixed-service model. They do not qualify a real device. Mild 2 kW has
no violated bound; its graph failure leaves continuous feasibility unresolved.
Passing a necessary bound proves no feasible trajectory.

The warm 2 kW joint path raises event peak by 0.407477 kW and the native
hypothetical cost objective by 0.076397, despite saving 0.318055 kWh. Import-energy
differences are decomposed into thermal electricity, battery conversion loss,
plain export and curtailment, closing within 4.0e-15 kWh. Plain exports carry no
renewable-origin attribution. The prior fixed-offer study has different arms and
is not a clean causal comparator; its negative results remain unchanged.

All three computational sources and matrices were sealed before the first full
graph capture. Each downstream input seal preceded its first consumption. The
source-freeze record binds nine EN03 stage files and four unchanged native source
files. The frozen stage README retains its pre-capture checkpoint. This dated
receipt adds observed outcomes without changing any sealed file or first result.
Development corrections, failed hand predictions and review findings remain in
the retained development and independent-review records.

The first [scientific payload](../../../../successors/joint-thermal-dispatch-v1/results/study.json)
has raw SHA256 `280171031213d53cccff2e4e8bb1c01d8835dfd614dbc66628a7e89d5917edd5`
and run ID `87f8083486aabb1496bb0130ff80761bc3211a3b412b35d7479f337f19404db4`.
The [verification receipt](joint-thermal-dispatch-v1-verification.json) binds
source, input, first-capture and reviewer evidence. Checks passed:

- 21 focused EN03 tests on Python 3.11 and 3.12, plus 13 original native tests.
- Independent short-horizon exhaustive oracles, coordinate-fixity and tariff
  invariance, midnight carry, necessary-bound counterexamples and error retention.
- An independent capture checker with 92,468 scalar comparisons, without
  importing any of the three computational stages. It verifies selected paths,
  ledgers, exact energy sums and bounds; it does not re-solve the full 48-hour
  optimum or independently reconstruct every unselected edge's physics.
- Complete first scientific JSON bytes reproduced on Python 3.12.14 and 3.11.16.
  Upstream EN04 generation/replay is verified only on Python 3.12.14.
- All three FND 0.1.0 envelopes passed existing read-only schema, semantic and
  actual-payload validation, with four tamper rejections. Hashes do not authenticate
  the underlying provenance or establish scientific validity.
- Isolated in-place data intake from a temporary working directory, with only
  native and consumer paths and ordinary socket/DNS APIs denied. It imports no
  EN04/EN05 model, and is not a copied source export or kernel sandbox.

No dependencies, environments, source copies, deployments or physical operations
were created. The Storage Guard reserve remains unmet, so copied source-export
and fresh-install execution remain pending. Empirical identification, uncertainty,
continuous control and provenance authentication remain open. The full portfolio
goal remains active; local additions and passing numerical checks do not complete
it or reconcile unavailable recovered laptop data.
