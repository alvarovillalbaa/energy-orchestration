# Fixed closing reserve for day-ahead photovoltaic delivery

The predecessor required a day to restore its actual opening stock.
This successor uses the same plant model and compares two commitment
selectors against the same closing reserve.
One selector also asks historical days to restore the actual opening.
The other can plan to use any opening inventory above the reserve.
Each policy carries its own realized closing stock across adjacent
observed days. [TalTech inverter archive](https://data.taltech.ee/records/6hayh-x0h25)

For a prescribed delivery sequence, denote the running uncapped net
charge by \(S_j\) and its running maximum, including zero, by \(M_j\).
With opening stock \(b\) and capacity \(C\), the greedy stock without
lower clipping is \(\min(b+S_j, C+S_j-M_j)\). A fully served day requires
all those values to be nonnegative and every power deficit to be within
the converter cap. The closing reserve adds the same two inequalities
at the last bin, now using the requested reserve in place of zero.
This yields an exact feasibility predicate for any opening and reserve.

The audit checks the opposite time direction by starting from the
requested terminal reserve and propagating required stock backward.
It independently reconstructs the chronological admission and dispatch,
checks the next commitment grid point and retains the exact observed
opening-specific counterfactual. The Cyprus DC point forecasts are a
distinct evidence source. This study reads the pinned EN-01 TalTech AC
interval tape with explicit mW units.

```sh
python3.12 -B -m unittest discover -s tests
python3.12 -B run.py replay --freeze-sha256 <recorded-pin>
python3.12 -B audit.py
```

[Protocol](protocol.json) · [Findings](../../docs/results/2026/11-25/pv-terminal-reserve-findings.md) · [Verification](../../docs/results/2026/11-25/pv-terminal-reserve-verification.json)
