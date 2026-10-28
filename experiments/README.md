# Synthetic study and frozen inputs

The pilot used seeds 0..5, all nine arms and 54 complete episodes. It observed no
execution failures, 36 injected fallback events and site-bus residual fractions
below 1e-15. Its paired objective interval crossed zero; the six-block pilot
does not establish power for an improvement threshold. Parameters and the
30-block final floor are retained as a bounded synthetic comparison, with no
superiority test or hosted-model hypothesis claimed. Latency and capacity were
adequate for the declared local budget; provider cost was zero.

The pilot preceded the additional nonfinite-action archive check and the
exploratory interaction summary. Those changes do not alter its nine arms, and
its original compressed trajectories remain replayable. Its working-tree
revision marker does not establish an exact original code commit. Only the
main study is bound to the complete source/protocol freeze. This is recorded
rather than retroactively assigning the pilot an immutable revision.

`freeze.json` hashes the source, tests, protocol, runner, export/verification
tools, package metadata and boundary document. The main runner checks their
bytes in the current tree and committed Git revision before opening main
outcomes. Protocol chronology is local Git evidence, not external preregistration.
The source data generator is frozen; the final synthetic seeds have no overlap
with pilot/development seeds. No provider responses or real data are involved.

First outcomes are write-once. `study.py replay` checks every saved episode and
does not invoke the policy. `verify.py` additionally validates all archived
decision/request/response/trace metadata through FND-01's public API, linked
bundles per run, all file hashes, denominators, numerical residuals, terminal
inventory, fallback counts and the oracle lower bound. Observation streams in
the exchange files are post-run archives indexed by request ID, never online
model inputs. Their forecast suffix hashes resolve against the immutable run
scenario; replay checks that association.

All cases are synthetic. Bootstrap intervals describe sensitivity over these
seeded blocks, not empirical confidence about buildings or microgrids. The
policy x forecast interaction and horizon/latency sweeps are exploratory.
The fixed execution order and bounded shared caches make latency descriptive;
it is not a controlled speed benchmark or a real-time guarantee.

