# Learning an equal-energy PV delivery shape

Each commitment covers five minutes and exactly matches the energy
in the previous observed block. Six forecast levels move that energy
between fifty-second groups. The fixed flat request is the baseline.
The other arms predict a centered shape from estimated hourly
climatology, recent measured power, or both. A quiet-history arm only
applies the combined forecast when the previous span is at most
300 W. The shapes are bounded and rounded on the inherited power
grid, with exact conservation of requested energy per window.
[TalTech data](https://data.taltech.ee/records/6hayh-x0h25) ·
[Previous shape study](../pv-causal-window-shape-v1.0.1/README.md)

Fit on June 16–24, then choose one arm per storage setting on
June 25–30. Fit and selection files are retained before evaluating
July–August. Calendar comparisons retain all the parent's windows
and midnight links, and share 346.5 Wh of deliverable stock, 81% round
trip efficiency and the two directional power limits. A separate
no-stock setting isolates direct service. Compare each gain with
the exact retrospective timing limit under the same constraints.
[Retrospective timing proof](../pv-window-timing-oracle-v1/README.md)

The model uses one measured inverter and earlier archive dates.
The results quantify delivery under ideal ten-second local dispatch
and a flexible request schedule within the five-minute commitment.

```sh
python3.12 -B run.py replay --freeze-sha256 <digest-from-verification>
```

[Findings](../../docs/results/2026/11-25/pv-learned-window-shape-findings.md) ·
[Verification](../../docs/results/2026/11-25/pv-learned-window-shape-verification.json)
