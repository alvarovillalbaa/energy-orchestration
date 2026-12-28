# Standby draw during carried PV service

This successor extends the [fixed-midnight debit](../pv-carry-midnight-debit-v1/README.md).
It places the same auxiliary energy either in each native ten-second
stock increment or at the end of every modeled day. It retains the
observed chronology and the arbitrary-order profile guarantee.

The stock envelope allows a finite run to spend some initial
inventory. An arbitrary sequence of days also requires each profile
to sustain its stock if repeated. Both comparisons keep the original
converter rating and target definition.

```sh
python3.12 -B -m unittest discover -s tests
python3.12 -B run_standby.py replay --freeze-sha256 <pin-from-verification>
python3.12 -B audit_standby.py --freeze-sha256 <pin-from-verification>
```

[Protocol](protocol.json) · [Findings](../../docs/results/2026/11-26/pv-distributed-standby-findings.md) · [Verification](../../docs/results/2026/11-26/pv-distributed-standby-verification.json)
