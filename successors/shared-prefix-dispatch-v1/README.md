# Shared-prefix thermal and battery dispatch

Version: `en03/shared-prefix-dispatch/1.0.0`.

The [protocol](protocol.json) fixes two synthetic futures that share their first
24 hours, two grid limits and two battery domains. The [derivation](reference.md)
explains the hard-feasible expected-cost terminal card and oracle comparison.
The [source binding](source-binding.json) and [freeze](freeze.json) precede the
first [capture](results/study.json) and [independent audit](results/independent.json).

```sh
python3 -B -m unittest discover -s successors/shared-prefix-dispatch-v1/tests
python3 -B successors/shared-prefix-dispatch-v1/study.py replay --freeze-sha256 FREEZE --study-sha256 STUDY
python3 -B successors/shared-prefix-dispatch-v1/study.py audit-replay --freeze-sha256 FREEZE --study-sha256 STUDY --audit-sha256 AUDIT
```

Source certificates are decoded in memory and reused in place. Only new prefix
proofs and composed witnesses are retained. These are conditional finite-model
results, with no physical validation or actuator authority. Source export and
fresh installation remain separate storage-gated checks.
