# Exact retrospective timing at equal five-minute energy

Let (g_i) be ten-second generation, (T) the request cap and
(P) the directional power limit, all in equal-duration energy units.
Let (G=sum g_i), (D) be the fixed window request, (S)
opening deliverable stock, (C) stock capacity and (eta=0.81).
The method checks (0le g_ile T).

In a deficit block, serve all generation directly. Allocate the
remaining requests first where the battery can deliver another
(min(P,T-g_i)), then in remaining request headroom. The block
attains (G+min(D-G,S,sum_imin(P,T-g_i))) delivered
energy. Total service plus stock increases by (G).

In a surplus block, put direct requests first where generation
exceeds (P), then in remaining generation. This delivers all
(D) and leaves (min(G-D,sum_imin(P,g_i))) available to
charge before the stock cap. This maximizes service plus stock.
Every time-independent upper bound used here follows from summing
the original ten-second limits and the bus ledger. Both bounds
are nondecreasing in cumulative service and cumulative service
plus stock. Since the witness attains both at each window boundary,
it is optimal on the full linked tape, including resets at gaps.

The solver uses each window's archived generation to place its
requests. It provides an information upper bound for the
[causal comparison](../pv-causal-window-shape-v1.0.1/README.md).
The request volume is fixed by preceding observations in both
studies.

```sh
python3.12 -B run.py replay --freeze-sha256 <digest-from-verification>
```
