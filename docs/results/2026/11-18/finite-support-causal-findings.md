# A known finite catalog can retain oracle information

Version: `en03/finite-support-causal/1.0.0`. Wider research goal: active.

The complete known source catalog allows a controller receiving only current
thermal/electrical observations to reproduce all nine feasible oracle optima.
All three individually infeasible source rows remain infeasible. Removing future
arrays from the online API therefore does not by itself remove future knowledge
already present in this declared predeployment library.

This is not a new prediction or energy-saving result. The source consists of
three exposed weather tapes at two grid limits. Their electric forcing is
identical across weather regimes. Current first-hour outdoor temperatures are
2.4019, -7.5981 and 9.4019 degrees C for mild, cold and warm respectively. Along
with the known grid limit, that initial observation uniquely identifies all six
conditions. The controller then uses the matching precompiled policy table.

The runtime observation has exactly nine fields: quarter index, battery energy,
most recent thermal boundary-state index, current base load/PV/wind/grid and
current held-hour outdoor/internal forcing. No scenario identifier, forecast,
future actual array, graph-edge ID or source hash enters that online view.
The full support and its optimal tables remain explicit prior information.

| Information contract | Continuous arm | Lattice arm |
| --- | --- | --- |
| Current thermal/electric, complete known support | 5 attaining runs; 1 source negative | 4 attaining runs; 2 source negatives |
| Electric-only, 4 kW, same three-weather support | No common first graph heat command | No common first graph heat command |
| Electric-only, 2 kW, same three-weather support | Cold already individually infeasible | Mild and cold already individually infeasible |

## What hiding thermal information changes

With thermal forcing hidden, all three weather cases at a fixed grid limit have
the same first electric observation and initial stocks. Any deterministic causal
first command must consequently be common to those cases. Each source case has
six admitted first-hour heat levels from thermal state zero. Their three sets
have empty intersection; the smallest pairwise separation between these levels
is about 0.105263 kW.

Those heat sets include all thermally admitted first commands, even before
battery/site restrictions. Empty intersection therefore rules out one common
full-service first command in this finite thermal graph. At 4 kW all three
weather cases are individually feasible in either battery domain, so this is a
new information obstruction rather than an inherited individual infeasibility.
The 2 kW support already contains source negatives; those remain a separate
reason the complete support cannot be served. No source member is dropped.

This result does not rule out continuous thermal control, feedback architectures
outside the registered graph, sensing with other channels or real buildings.
It concerns exact point-valued held forcing, finite storage targets and this
particular information contract. The gap is not a metrology uncertainty bound.

## Execution and numerical evidence

The [protocol](../../../../successors/finite-support-causal-v1/protocol.json),
[source binding](../../../../successors/finite-support-causal-v1/source-binding.json)
and freeze precede the first new execution. All 68 owner bindings and the
separately owned EN05 admission artifact remain unchanged. The old compressed
certificates are read in place; only necessary witness views are decoded in
memory. No source tree or proof archive is copied.

The [study](../../../../successors/finite-support-causal-v1/results/study.json)
retains twelve condition/arm rows and four blind-information rows. Its nine
attaining runs execute 1,728 current-only quarter decisions and 432 held thermal
commands. Every quarter closes the battery and site bus exactly under the source
binary64-real coefficients and original rounded combined load. Terminal battery
inventory is 1 kWh and terminal thermal state zero; lattice rows retain their
quarter-kWh inventory restriction. Each exact import total equals its inherited
oracle optimum. Earlier continuous-versus-lattice gaps are unchanged.

The [separate audit](../../../../successors/finite-support-causal-v1/results/independent.json)
imports neither the new controller nor experiment module. It reconstructs all
nine traces, checks the 1,728 exact quarter balances and 3,024 thermal-command
fields, retains all three source negatives and independently rebuilds all four
blind cases. Thermal commands match previously admitted graph edges. The full
plant equations and global Bellman certificate are inherited hash-bound proofs;
they are not newly recomputed by this information study. Shared source admission,
decoding, definitions and canonical hashing remain explicit dependencies.

Eighteen authored controls pass per existing Python 3.11/3.12 runtime. A
pre-freeze review strengthened the future-invariance control to mutate the real
environment tape, exercise the observation builder and verify refusal at the
later observable divergence; the earlier passing receipt is preserved. All four
exact study/audit replays pass. Analysis/CSV readback passes on both runtimes;
five FND envelopes and fifteen in-memory integrity forgeries are checked.
Integrity does not establish physical validity or causal generalization.

The 13 native unit tests also pass on both runtimes. The unchanged original
270-episode study and prior full global audit are retained evidence, without a
new full replay claim here. The [verification](finite-support-causal-verification.json)
records actual checks and preservation. The [twelve-row CSV](finite-support-causal-conditions.csv),
[four blind cases](finite-support-causal-blind.csv) and [analysis](finite-support-causal-analysis.json)
keep all denominators and exact inherited objective values.

## Remaining uncertainty question

This standalone exact-coefficient research runtime establishes attainability on
the complete known support. It establishes no forecast skill, robustness to a
new future branch, calibrated sensing, empirical efficiency or physical plant
optimum. It is separate from the native integer-state Simulator and from any
actuator or operating permission. Off-support current inputs refuse before
controller-state mutation; an unseen future can remain indistinguishable before
its first divergence, so no unseen-future service guarantee follows.

The next causal uncertainty study needs registered futures that share an
observable prefix and independently qualified forecast information. EN05's
adaptive thermal capability still needs explicit whole-site admission; this
old graph has not silently gained that capability. New observations, physical
validation, source export and fresh installation remain pending. Storage Guard
still refuses large operations. No publication, infrastructure or recovered-
laptop integration occurs. The full research goal remains active.
