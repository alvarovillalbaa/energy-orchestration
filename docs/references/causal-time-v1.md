# Causal forecast time correction v1

Added 2026-11-16. The active successor `en03-causal-time/1.0.1` corrects a
forecast-information boundary without changing the original optimizer or
physical model. It parses actual timestamp instants before admitting a
scenario, observation or state update. Existing baseline source, configuration,
archive and study outcomes remain unchanged.

## Reproduced defect

The original `Scenario.__post_init__` and `Simulator.observe` compare timestamp
strings. With a scenario beginning at `2026-01-01T00:00:00Z`, a forecast issued
at `2025-12-31T23:00:00-02:00` passes both string checks. That forecast was
actually issued at `2026-01-01T01:00:00Z`: one hour after the observation.
The [retained counterexample](../../successors/causal-time-v1/results/counterexample.json)
reproduces baseline admission and successor refusal.

The converse also fails: a forecast issued at `2026-01-01T00:00:00Z` is rejected
for a scenario beginning half a second later at
`2026-01-01T00:00:00.500000Z`. Lexical ordering treats the unpadded `Z` and
fractional separator differently even though the issuance is causal.

The original [source specification](../specs/EN-03-energy-orchestration.md)
requires UTC information chronology and forbids backfilled information becoming
historical controller knowledge. It does not explicitly prohibit aware offset
representations. The successor therefore accepts explicit `Z` or `+/-HH:MM`
offsets and normalizes their actual instants to UTC, instead of merely rejecting
offset inputs. Naive local timestamps, invalid calendar dates and precision
beyond six fractional digits are unsupported and rejected.

Independent review of the first 1.0.0 implementation found an additional parser
defect: Python 3.12 normalizes malformed offset minutes such as `+00:60`,
`+01:99` and `-00:60` instead of rejecting them. Version 1.0.1 explicitly checks
offset hours 00–23 and minutes 00–59 before datetime parsing, following
[RFC 3339 section 5.6](https://www.rfc-editor.org/rfc/rfc3339.html#section-5.6).
Valid minute 59, negative offsets and `-00:00` remain supported. These range
checks correct malformed syntax without rejecting equivalent valid instants.

Before correction, all first-version source, tests, protocol, results, docs
and receipt were retained in a bounded 19,997-byte archive, verified member by
member against the original bytes. The
[history manifest](../../successors/causal-time-v1/history/1.0.0/manifest.json)
binds its 12 members and records the malformed offsets actually accepted by
1.0.0. Ordinary first-version result files and the first verification receipt
remain unchanged. The [correction protocol](../../successors/causal-time-v1/protocol-v1.0.1.json)
and new result/receipt paths distinguish this inspected correction from the
first implementation; no original repository freeze is changed.

## Corrected boundary

- Forecast issuance must be no later than the scenario start and the observation
  that uses it. Comparisons use aware UTC datetime values.
- Source timestamps normalize to six fractional digits in UTC. Observation
  timestamps use the existing simulator representation; equivalent instants
  supplied with offsets are accepted after normalization.
- Actual and forecast arrays must contain the same 1–96 rows. Their temporal
  meaning remains the original fixed 0.25-hour interval: row `i` starts at
  `start + i × 900 s`. No variable-step interpretation or resampling is added.
- Every observation must match its row time, current frame, forecast suffix,
  remaining horizon and integer battery-state lattice. Cross-midnight and
  date-rollover horizons are supported; no same-day restriction is assumed.
- Power and tariff channels must be finite numeric values; booleans and strings
  cannot enter as measured numeric samples. The existing physical sign, price
  and power constraints still apply.
- Bad reset, observation and step inputs are rejected before changing state,
  index, operation records or the execution ledger. Existing duplicate-operation
  and stale-observation behavior is preserved.

`Simulator` exposes the guarded reset/observe/step boundary for direct use.
Successor `run` normalizes and validates the entire immutable scenario before
the original bounded policy loop receives any row. This reuses the exact
controller/physics behavior. `replay` verifies the original submitted scenario,
its normalized representation, source bindings, archived decisions and score.
The optional oracle remains explicitly `perfect_future_research_bound`; it is
never relabeled as a causal competitor.

The correction establishes timestamp/provenance consistency. It cannot prove
that an externally supplied forecast was genuinely published at its asserted
issuance time or that its numerical values were produced without future data.
That requires independently retained source vintages. The shipped scenarios
remain synthetic.

## Frozen study and release lineage

This clean checkout already differed bytewise from all 16 paths in
`experiments/freeze.json` before the correction. The
[existing release record](../release.md) explains terminal-newline normalization
and maintenance of export/verification tools after the study. The original
frozen bytes remain in `experiments/frozen-source.tar.gz`; this successor does
not rewrite that archive or regenerate the original freeze.

The first successor check correctly refused current bytes against the original
byte hashes; five tests stopped at that source-binding gate. This failure is
retained in the verification receipt. We then followed the existing owner
verifier's lineage rule: verify all 16 original archive-member hashes, compare
the 14 non-maintenance paths with current content allowing only terminal-newline
normalization, and independently pin the two maintained export/verifier tools.

The new [baseline binding](../../successors/causal-time-v1/baseline-binding.json)
pins all 16 current committed-release files exactly at baseline commit
`da1ad4df12bcb0e9411cbfd34b3db4bdc881353e`, along with the original manifest
and archive digests. Its own digest is pinned in successor code. Runtime
admission and replay refuse changed source bytes. This is an explicit successor
source binding, not a replacement freeze or a claim that current bytes match
the old manifest. Code and tests live under `successors/causal-time-v1/`, away
from the original package/test paths.

## Verification and scientific limits

Eleven focused tests cover the one-hour future-issuance counterexample,
fractional-second ordering, equivalent offsets, naive/bad timestamps, finite
channels, fixed row chronology, date rollover, refusal before mutation,
duplicate execution, future-actual invariance, source/normalization tampering,
and explicit oracle labeling, including offset component boundary cases.
The original 13 unit tests passed before the correction; their source files
remain byte-identical. They were not rerun for this successor-only syntax fix.

The [active bounded equivalence matrix](../../successors/causal-time-v1/results/v1.0.1/equivalence.json)
uses the six existing synthetic regime seeds and rule/MPC/robust policies for
12 intervals: 18 comparisons and 216 decisions. Normalized scenarios produce
the same executed actions and complete score vectors as the original supported
canonical-UTC runs. Timing is not compared. This is an implementation check,
not a new independent study, sample-size increase or policy-performance claim.

The [active successor demo](../../successors/causal-time-v1/results/v1.0.1/demo.json) retains
an eight-decision source-bound example and replays without a policy call. The
[correction verification receipt](../results/2026/11-16/causal-time-v1.0.1-verification.json)
records tests, source lineage and original-study replay results. Reproduction
commands are in the [successor README](../../successors/causal-time-v1/README.md).
The [first verification receipt](../results/2026/11-16/causal-time-v1-verification.json)
retains the original 270-run/25,920-decision replay result. That full replay is
not repeated for 1.0.1 because its original source and configuration bytes are
unchanged; the new equivalence matrix and successor replay are repeated.

The old generated study uses canonical UTC timestamps with forecasts issued a
day earlier. The reproduced offset/fractional defects do not by themselves
invalidate those retained results. No physical accuracy, measured microgrid
performance, hosted model, actuator access, economic saving or deployment
qualification is added by this correction.
