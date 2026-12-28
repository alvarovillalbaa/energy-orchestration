# Carrying PV inventory with a fixed midnight debit

The [carry study](../pv-causal-carry-v1/README.md) links consecutive
days without charging or losing stock at their seam. Here a fixed
bill of delivered-stock energy must be paid at each modeled midnight.
The battery retains the inherited capacity, efficiency and converter
limits. Each date retains its archived block summary and service target.

For a day profile write A for the greatest prefix loss, H for the
capacity less the greatest suffix loss, and M for its least net
inventory increment before capacity clipping. Maximum charge gives
the greatest reachable next state. From an opening x at least A,
the worst closing stock is `min(x+M,H)`. Paying a debit d then leaves
that quantity minus d for the next day.

For chronology, a handoff from date i to date j in the same run can
guarantee j's prefix only if
`H_i + sum(M_k for i<k<j) - (j-i)*d >= A_j`.
The least of these exact pair bounds determines the maximum supported
debit. The full initial battery is already limited by the first-day
suffix, so no stronger run-start capacity condition arises. To size
the minimum run-start stock, propagate the required reserves backward
with the debit included at every linked midnight.

For arbitrary repetition and order, the least common opening is the
largest A. Every profile must support the debit from its net gain M,
and the least H must cover that common opening plus the debit. The
least of those two margins determines the maximum sustainable debit.
If the gain margin fails, repeating the offending profile depletes
any finite starting stock. If the suffix margin fails, the adverse
handoff can fail even from a full battery. Lower service weakens both
constraints, permitting exact integer search for the minimum reduction.

The audit verifies each boundary by forward propagation and reproduces
the chosen replays from the raw recorded PV. The debit is an assumed
absolute energy bill applied at midnight. Time-dependent standing
loss, charging changes and field performance remain open.

```sh
python3.12 -B -m unittest discover -s tests
python3.12 -B run_debit.py replay --freeze-sha256 <recorded-pin>
python3.12 -B audit_debit.py --freeze-sha256 <recorded-pin>
```

[Protocol](protocol.json) · [Findings](../../docs/results/2026/11-26/pv-carry-midnight-debit-findings.md) · [Verification](../../docs/results/2026/11-26/pv-carry-midnight-debit-verification.json)
