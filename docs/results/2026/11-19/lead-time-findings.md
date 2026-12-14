# EN03 perfect branch announcement timing

All integer announcement times0..24 were retained on the same exposed
48h mild-prefix/cold-or-warm tree, with authored half/half weights. At4kW,
an announcement through hour17 attains the same expected import as knowing
the branch at hour0. Positive delay penalties occur at hours17,19,20,21,22,23
(a penalty at h means delaying from h to h+1). The18-to19 step is flat.
Both battery domains have the same total timing value,0.122449kWh rounded,
despite different absolute import. This is conditional finite-model evidence.

The2kW cold branch remains infeasible even with perfect initial information;
therefore all25 announcement times lack an all-branch policy in both domains.
All100 negative trajectory-role rows are retained. This does not assert that
the warm branch is individually infeasible.

| Announcement hour | Continuous import lower bound,kWh | Lattice import lower bound,kWh | Remaining perfect-information value lower,kWh | Remaining value upper,kWh |
| --- | --- | --- | --- | --- |
| 0 | 56.793149681695 | 57.118127268669 | 0.000000000000 | 0.000000000000 |
| 1 | 56.793149681695 | 57.118127268669 | 0.000000000000 | 0.000000000000 |
| 2 | 56.793149681695 | 57.118127268669 | 0.000000000000 | 0.000000000000 |
| 3 | 56.793149681695 | 57.118127268669 | 0.000000000000 | 0.000000000000 |
| 4 | 56.793149681695 | 57.118127268669 | 0.000000000000 | 0.000000000000 |
| 5 | 56.793149681695 | 57.118127268669 | 0.000000000000 | 0.000000000000 |
| 6 | 56.793149681695 | 57.118127268669 | 0.000000000000 | 0.000000000000 |
| 7 | 56.793149681695 | 57.118127268669 | 0.000000000000 | 0.000000000000 |
| 8 | 56.793149681695 | 57.118127268669 | 0.000000000000 | 0.000000000000 |
| 9 | 56.793149681695 | 57.118127268669 | 0.000000000000 | 0.000000000000 |
| 10 | 56.793149681695 | 57.118127268669 | 0.000000000000 | 0.000000000000 |
| 11 | 56.793149681695 | 57.118127268669 | 0.000000000000 | 0.000000000000 |
| 12 | 56.793149681695 | 57.118127268669 | 0.000000000000 | 0.000000000000 |
| 13 | 56.793149681695 | 57.118127268669 | 0.000000000000 | 0.000000000000 |
| 14 | 56.793149681695 | 57.118127268669 | 0.000000000000 | 0.000000000000 |
| 15 | 56.793149681695 | 57.118127268669 | 0.000000000000 | 0.000000000000 |
| 16 | 56.793149681695 | 57.118127268669 | 0.000000000000 | 0.000000000000 |
| 17 | 56.793149681695 | 57.118127268669 | 0.000000000000 | 0.000000000000 |
| 18 | 56.793336005137 | 57.118313592111 | 0.000186323442 | 0.000186323443 |
| 19 | 56.793336005137 | 57.118313592111 | 0.000186323442 | 0.000186323443 |
| 20 | 56.793351160507 | 57.118328747481 | 0.000201478811 | 0.000201478812 |
| 21 | 56.793722178951 | 57.118699765925 | 0.000572497255 | 0.000572497256 |
| 22 | 56.794460321286 | 57.119437908260 | 0.001310639591 | 0.001310639592 |
| 23 | 56.841339400238 | 57.166316987212 | 0.048189718543 | 0.048189718544 |
| 24 | 56.915598440610 | 57.240576027583 | 0.122448758914 | 0.122448758915 |

Import lower bounds truncate outward at12 decimal places;each actual import
is less than that bound plus1e-12kWh. Exact rationals and both outward endpoints
for every scalar are in the [complete100-point CSV](lead-time-frontier.csv).
The final remaining value is exactly2205840740081513/18014398509481984kWh.

For a worked example, an hour23 announcement leaves about0.048190kWh of
avoidable expected import compared with an hour0 announcement. Receiving the
announcement at23 instead of waiting for natural branch identification at24
therefore saves about0.074259kWh. The finite support becomes physically
distinguishable at24;the earlier signal is an authored perfect announcement,
not evidence that a real forecaster can provide seven hours of reliable lead.

The [frozen protocol](../../../../successors/lead-time-v1/protocol.json) and
[recurrence derivation](../../../../successors/lead-time-v1/reference.md)
define the common prefix. The terminal value at r is the pointwise mean of
accepted branchwise continuations on their feasible intersection. Solving
the first r hours gives the exact expected minimum. Earlier information can
be ignored,so the policy sets are nested and E0<=...<=E24. The audit verifies
that inequality directly without discarding zero penalties.

The [study](../../../../successors/lead-time-v1/results/study.json) stores
all200 roles and100 complete compact attaining paths, plus23 new compressed
certificates totaling9,393,088bytes. The [separate audit](../../../../successors/lead-time-v1/results/audit.json)
checks42,248 quarter transforms through1,861,214 grouped exact applications,
2,096 mean-envelope checks,19,200 exact bus quarters,4,800 carried thermal
hours and72,200 Decimal scalar comparisons. Fifty branch pairs share every
pre-announcement action and stock. Existing global branch-prefix/suffix and
endpoint proofs are bound and reused in place,not globally recomputed here.

The [roles](lead-time-roles.csv),[all19,300 battery stocks](lead-time-battery-stocks.csv)
and [all4,900 thermal stocks with4,800 edge identifiers](lead-time-thermal-stocks.csv) expose the
full matrix. Actions are reconstructed with a shared source constructor and
then independently checked against bus equations,limits and private70digit
Decimal thermal dynamics. Exact arithmetic and inherited physical assumptions
are shared;the audit is a separate algorithm,not a formal proof checker.

The [verification receipt](lead-time-verification.json) records25 development
controls per runtime,four exact study/audit replays in Python3.11/3.12,
13 native tests per runtime and the original270-episode/25,920-decision replay.
Five FND-01 derived artifact envelopes pass15 metadata/integrity tamper checks;
12 altered complete reports fail audited integrity binding. These refusal
checks do not repeat global optimization for each altered report.

Two pre-freeze development failures are preserved: a missing output directory
and an import priority error caught by short/empty-prefix controls. Neither
produced a scientific freeze or outcome. Frozen files and first outcomes are
unchanged. The [portfolio receipt](../../../../../docs/results/2026/11-19/lead-time-verification.json)
links exact preservation of1,176 older owner files and the other23 repository
statuses. No commits,branches,pushes,PRs,installs or new EN05 admission were made.

There are no new measurements,empirical forecast vintages,probability
calibration,physical validation,continuous thermal control or operating
authority. The source tree was not exported or freshly installed because
Storage Guard remains below its reserve;the separate EN05 finite-policy
capture was not started. Recovered laptop data remains uninspected.

The next scientific step is an independently authored information model with
imperfect or ambiguous signals and explicit support coverage. Real forecast
skill and out-of-support behavior need their own evidence rather than a
promotion of this perfect-announcement timing contrast.
