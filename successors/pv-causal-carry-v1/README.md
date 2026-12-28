# Causal PV service with carried inventory

The [daily tolerance study](../pv-causal-tolerance-v1/README.md)
selects each date's opening inventory independently. This successor
links the closing stock to the next opening wherever the archive has
consecutive admitted dates. It compares the observed chronology with
an invariant reserve for any repetition or ordering of the same 56
fixed day profiles.

With an upper terminal bound of the physical capacity, maximum charge
and mandatory discharge give the highest attainable stock after each
observation. The action is causal. Let A be the greatest prefix loss
of any compatible trace, H the capacity less its greatest suffix loss,
and M the least net stock increment with full accepted charge before
capacity clipping. All tested levels retain nonnegative M and the
parent's power and drawdown guarantees. From opening stock x at least
A, the worst closing stock is `min(x+M,H)`. The minimum of the two
terms can be reached by a worst daily increment or a worst suffix.

An upcoming reserve r is attainable exactly when r is at most H and
the current opening is at least `max(A,r-M)`. Backward propagation
from a zero final reserve gives the least admissible opening of each
consecutive run. For arbitrary order, let A* be the largest A and H*
the smallest H. The interval `[A*,capacity]` is invariant exactly when
A* is at most H*. Otherwise a worst suffix can precede a day that
needs a higher opening. Monotonicity of A, H and M with respect to
service permits exact integer search over the uniform reduction.

The independent audit verifies the chronological brackets by forward
propagation of worst stock, confirms the stationary interval and
replays all actual midnight inventories. Each chronological run has
one adjustable starting inventory. An excluded day breaks the observed
chain. The arbitrary-order arm composes fixed day-profile contracts
with their first-window requests kept intact.

```sh
python3.12 -B -m unittest discover -s tests
python3.12 -B run_carry.py replay --freeze-sha256 <recorded-pin>
python3.12 -B audit_carry.py --freeze-sha256 <recorded-pin>
```

[Protocol](protocol.json) · [Findings](../../docs/results/2026/11-26/pv-causal-carry-findings.md) · [Verification](../../docs/results/2026/11-26/pv-causal-carry-verification.json)
