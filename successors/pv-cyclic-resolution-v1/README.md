# Ten-second and five-minute PV service with a closed daily battery balance

EN-03 uses measured AC power from the hash-pinned EN-01 projection.
At each five-minute origin, the target is the mean of the preceding
five minutes. Each day can use one scaled version of this schedule.
Compare the maximum fraction delivered in every bin with the same
daily opening and ending battery stock. Fix deliverable capacity
at 346.5 Wh, round-trip efficiency at 81%, and charge and discharge
power at 2,100 or 4,620 W. [EN-01 projection](../../../solar-capture/successors/pv-ten-second-ramps-v1/README.md) · [Source archive](https://data.taltech.ee/records/6hayh-x0h25)

For a given fraction, net stock change in one bin is the lesser of
surplus and charge power, times charging efficiency and duration,
or the negative deficit times duration. Discharge power is a separate
constraint. Positive surplus can be curtailed. Let `S` be the sum of
net increments after limiting charge power. Periodic delivery requires
`S >= 0`. It also requires stock capacity to cover the largest cumulative
deficit over a circular interval. That deficit is the greater of the
largest ordinary drawdown and the largest ordinary stock gain minus `S`.
For sufficiency, the greedy capacity clamp has a fixed point at capacity
plus the most negative suffix sum, including the empty suffix. The
circular deficit bound ensures that this trajectory never runs dry.

Averaging generation within a five-minute target window preserves its
total energy and reduces the peak deficit. The capped net increment is
a concave function of generation. Its increment on the averaged window
is therefore at least the sum of the underlying fine increments.
The coarse model also sees fewer circular intervals. These properties
make the coarse maximum a relaxation. Comparison on the same fixed
energy budgets quantifies the resulting optimism for this site.

Integer arithmetic certifies the largest feasible fraction on the
1-basis-point grid. Feasibility is monotone as the requested fraction
rises. The independent audit rebuilds generation and targets from the
source file and propagates minimum required stock backward over two
copies of each day. At the feasible fraction it closes the daily stock
and checks charge, spill and discharge at every bin. The blocked next
fraction bounds the continuous maximum within one basis point.

```sh
python3.12 -B -m unittest discover -s tests
python3.12 -B run.py replay --freeze-sha256 <recorded-freeze-sha256>
python3.12 -B audit.py
```

[Protocol](protocol.json) · [Findings](../../docs/results/2026/11-25/pv-cyclic-resolution-findings.md) · [Verification](../../docs/results/2026/11-25/pv-cyclic-resolution-verification.json)
