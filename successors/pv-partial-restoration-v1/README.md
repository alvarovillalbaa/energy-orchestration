# Partial restoration of opening PV battery stock

Keep the shared 50% closing reserve from the previous study. Each policy
chooses how much of the opening balance above that reserve it requires
historical days to restore. The endpoints reproduce the reserve-only and
restore-opening selectors. Each fraction is tested with both 13 and 14
supporting days out of the last 14 complete days.
[TalTech inverter archive](https://data.taltech.ee/records/6hayh-x0h25)

The first 14 admitted June days seed the histories. The next eleven select
one policy per converter limit using delivery with the reference's minimum
number of complete days. July and August test the fixed selection on all
56 original dates. All ten predeclared policies are also replayed to show
the delivery and service tradeoff. Development begins empty in June and
evaluation starts empty in July. Subsequent carry within each partition
uses each policy's exact closing balance except across source gaps.

The audit starts at each terminal requirement in reverse time, which
produces both an opening-stock lower bound and a terminal-stock upper
bound. It checks a selected commitment and its first excluded grid point,
and reconstructs the dispatch energy and inventory independently.

```sh
python3.12 -B -m unittest discover -s tests
python3.12 -B run.py replay --freeze-sha256 <recorded-pin>
python3.12 -B audit.py
```

[Protocol](protocol.json) · [Findings](../../docs/results/2026/11-25/pv-partial-restoration-findings.md) · [Verification](../../docs/results/2026/11-25/pv-partial-restoration-verification.json)
