# TalTech buffer sizing with first-cell cutoff in series

The [EN-02 series study](../../../storage-density/successors/hakadi-series-window-v1/README.md)
provides minimum and maximum terminal work over independent ±25 mV
cutoff offsets and a 0–50 mAh advance of either recorded charge origin.
EN-03 screens each pair against the terminal stock and discharge power
of each of the three [verified lossy-buffer cases](../solar-sodium-lossy-stock-v1/README.md).

Use the fixed reference series power floor of the EN-02 pair. The
number of equivalent strings implied by power equals required watts
divided by the floor. If that scale covers the work requirement
even at minimum string work, the power scale suffices across the
admitted variations. If the scale falls short even at maximum work,
energy requires a larger scale throughout the band. Else the bounds
do not settle the same classification for all variations. Scaling is
continuous at the string-terminal boundary. It assumes repetitions
of the same modeled pair and does not qualify an assembled pack.

The audit checks the saved classifications and scale endpoints by
multiplication. Input hashes identify exact producer results and
verification receipts. No producer library or raw measurements
are imported.
