# Carrying battery inventory across five-minute PV schedules

This EN-03 study binds the earlier
[EN-03 reserve result](../pv-direct-reserve-v1/README.md) and both the
[EN-01 cohort and observation projection](../../../solar-capture/successors/pv-causal-bands-v1/README.md)
by digest. Keep all July and August origins with 30 completed history
bins and 30 recorded target bins. Adjacent five-minute windows on the
same source date form one inventory chain. A missing window or the
next date ends the chain. Complete scored days run from 00:05 to
midnight. [TalTech inverter data](https://doi.org/10.48726/6hayh-x0h25).

All three schedules are constant for the next five minutes. The first
holds the latest completed ten-second mean. The second holds the mean
of the preceding five minutes. The third uses the same completed
five minutes to find the constant delivery level whose past replay
would give zero stock change at 90% efficiency in each direction.
Solve that balance on each piece between measured powers. The
stock change decreases strictly as the delivery level increases, so
there is one unique root in the past power range. Targets after an
origin are used only for scoring.

On each modeled ten-second bin, surplus charges the battery and any
deficit discharges it. Inventory is continuous across scored windows.
The exact minimum capacity is the range of cumulative stock changes
along the chain, including the starting zero. Choose opening stock
equal to the negative minimum prefix. The peak surplus and deficit
give independent directional power requirements. Report the largest
capacity among the same windows when scored with an independent
opening stock, and the increase caused by carry. A backward interval
reconstruction checks feasibility at the reported capacity and rejects
a strictly smaller one. The starting stock can use hindsight for the
capacity certificate. The three delivery sequences are causal.

At unit efficiency, the preceding-block mean makes the net bus
energy over consecutive windows telescope to the difference
between the final target block and the first preceding block. With
losses the same difference is reduced by the accumulated conversion
losses. This identity checks the full run, including the distinction
between net drift and intra-run capacity.

Compare exact capacity, power gates at 2,100 and 4,620 W in each
direction, and a 385 Wh capacity sensitivity. The latter is the
energy of a modeled 4,620 W inverter output held for five minutes.
The primary comparison asks whether the efficiency-balanced
schedule lowers median carried capacity and preserves the complete
day count through the larger power gate. All schedules retain their
different delivered energies. The results concern observed AC
means, fixed efficiencies and a modeled store over supported chains.

```sh
python3.12 -B run.py replay --freeze-sha256 <digest-from-verification>
```
