# Delayed cold alerts and microgrid import

EN-03 computes the exact import optimum for a synthetic cold-alert
channel arriving at each hour up to the point where the two forcing
branches diverge. The battery and thermal inventories are carried
through the alert without resets.

- [Method and proof](reference.md)
- [Frozen protocol](protocol.json)
- [Complete frontier](results/study.json)
- [Independent audit](results/audit.json)
- [Findings](../../docs/results/2026/11-24/delayed-alert-findings.md)

Pass the freeze digest from the
[owner verification](../../docs/results/2026/11-24/delayed-alert-verification.json)
as `DELAYED_ALERT_FREEZE_SHA256`.

```sh
python3 -B run.py replay --freeze-sha256 "$DELAYED_ALERT_FREEZE_SHA256"
```
