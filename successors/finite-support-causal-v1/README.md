# Current-only decisions on the known finite support

Version: `en03/finite-support-causal/1.0.0`.

The [protocol](protocol.json) fixes all twelve source condition/arm rows and
four thermal-blind information checks. The [derivation](reference.md) separates
causality with a complete public policy library from forecasting under genuinely
unknown future branches. No old optimum, input or first failure is rewritten.

The [source binding](source-binding.json) and [freeze](freeze.json) precede the
first [study](results/study.json) and [separate audit](results/independent.json).
All source certificates are read in place. Decoded views and runtime traces
exist only in memory; no old source tree or full proof archive is copied.

```sh
python3 -B -m unittest discover -s successors/finite-support-causal-v1/tests
python3 -B successors/finite-support-causal-v1/study.py replay --freeze-sha256 FREEZE --study-sha256 STUDY
python3 -B successors/finite-support-causal-v1/study.py audit-replay --freeze-sha256 FREEZE --study-sha256 STUDY --audit-sha256 AUDIT
```

This is a standalone exact-coefficient research runtime. It is not the native
integer-state Simulator, an actuator controller, physical qualification or
forecast-skill evidence. Source export and fresh installation remain separate
storage-gated checks.
