# Solar buffer energy-to-power requirement and sodium-ion cutoff

This study binds the EN-01 lossless common-capacity bracket
at the minimum converter rating and the EN-02 terminal-window
exchange. The inputs come from separate local checkouts and
are accepted by version, digest and declared units. The
consumer executes with the Python standard library.
[Solar producer](../../../solar-capture/successors/pv-slew-local-stock-v1/README.md) ·
[Cell producer](../../../storage-density/successors/hakadi-terminal-window-exchange-v1/README.md)

Let C be required usable stock in Wh and P be converter rating
in W. For a discharge-side resource with work E and power
floor p, scaling by C/E meets the stock requirement and
scaling by P/p meets the rating screen. The rating scale
already meets stock exactly when E/p ≥ C/P. A constant
discharge conversion factor applied to both E and p would
cancel from E/p. The comparison inherits the ideal lossless
stock bracket from EN-01.

The cutoff-shift arm pairs low work with high recorded power
floor and high work with low power floor. Both bound duration
uniformly over the admitted effective cutoff and adjacent
samples. Work can only fall as cutoff increases. The recorded
current floor cannot fall because the discharge prefix gets
shorter. Thus the power-sufficient states extend below the last
passing grid point, and the energy-dominant states extend above
the first grid point where strict energy dominance is proved.
The gap retains sensitivity, grid resolution and the inherited
interval on minimum solar capacity. A tie counts as power
sufficient.

This is a discharge-resource screen for four archived cell
traces. It uses no charging behavior, series-string constraints
or battery response to varying demand. Calibrated losses and
an actual common storage design remain open.

Run run_duration.py with seal, then capture with the printed
freeze digest. Replay and audit take the freeze and study
digests as arguments. The flags --solar-root and --storage-root
accept separate checkout locations.
