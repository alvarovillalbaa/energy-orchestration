# Causal restoration with corrected ordered-tape evidence

The [first study](../pv-causal-restoration-v1/README.md) captured
the causal feasibility certificates. Its audit detected an
aliased witness. Both ordered generators evaluated the same final
loop variable, so both emitted descending PV power within blocks.
[First audit failure](../../docs/results/2026/11-26/pv-causal-restoration-initial-audit.json)

This version recomputes each ascending replay from the bound
EN-01 projection and parent-level inputs. The measured and
descending ledgers, initial stock bands, all causal certificates
and their summaries retain exact parity with the first result.
The independent audit checks the correction boundary and
reconstructs all certificate and policy values.

```sh
python3.12 -B -m unittest discover -s tests
python3.12 -B run_corrected.py replay --freeze-sha256 <recorded-pin>
python3.12 -B audit_corrected.py
```

[Corrected findings](../../docs/results/2026/11-26/pv-causal-restoration-findings.md) ·
[Verification](../../docs/results/2026/11-26/pv-causal-restoration-verification.json)
