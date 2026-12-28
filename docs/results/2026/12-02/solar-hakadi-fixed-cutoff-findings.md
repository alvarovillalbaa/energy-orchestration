# One cutoff across the TalTech buffer timer range

A single nominal cutoff at each rate retains the modeled
minima of **105 strings at 1C** and **55 at 2C** over all
equivalent persistence from 0 to 2 s. The AC requirement
stays at 1,015 W and the witnessed stock at approximately
54.744 Wh. The added common offset represents a shift in the
programmed threshold that affects both cells. The model also
keeps the original independent cell offsets of ±25 mV.
[TalTech data](https://data.taltech.ee/records/6hayh-x0h25) ·
[Verified Hakadi bands](../../../../../storage-density/docs/results/2026/12-02/hakadi-fixed-cutoff-band-findings.md)

| Rate and count | Continuous extra halfwidth (mV) | Guaranteed on 1 mV grid (mV) | Guaranteed on 5 mV grid (mV) | Guaranteed on 10 mV grid (mV) |
|---|---:|---:|---:|---:|
| 1C, 105 | 5.1995–5.2005 | 5.100 | 4.100 | 1.299 |
| 1C, 106 | 23.1495–23.1505 | 22.700 | 22.599 | 22.599 |
| 2C, 55 | 0.9005–0.9015 | 0.800 | 0.001 | 0.001 |
| 2C, 56 | 33.495–33.496 | 33.391 | 32.599 | 32.599 |

For 55 strings at 2C, the model needs a 1 mV grid to tolerate
±0.5 mV of additional common error. Both coarser grids need
56 strings at the same tolerance. All three grids need 56
strings at ±1 mV. At 1C and ±5 mV, 105 strings suffice on
the 1 mV grid and both coarser grids need 106. The strict
outer bounds on the best grid halfwidth are 0.001 mV above
the guarantees in the table. The count statements use the
fixed witnessed stock. A different dispatch with less stock
could change the coarse-grid requirement.

The consumer replay reconstructed the count decisions from
18 pinned files with storage-side JSON artifacts only, in a
read-only, network-denied Gitless export. Both altered pins
were rejected. All 13 native unit tests passed. The derived
voltage margins describe reconstructed discharges and a fixed
conversion factor. Connected pack behavior, charge acceptance
and converter compatibility require separate evidence.

[Request](../../../../successors/solar-hakadi-fixed-cutoff-v1/request.json) ·
[Count certificate](../../../../successors/solar-hakadi-fixed-cutoff-v1/results/study.json) ·
[Verification](solar-hakadi-fixed-cutoff-verification.json)

```sh
python3.12 -B tools/verify_solar_hakadi_fixed_cutoff.py \
  successors/solar-hakadi-fixed-cutoff-v1/results/study.json \
  --producer-receipt-sha256 0b5d6d8e45f8906e5b51335dfe6a95a3311bbd670222d8d82053d63482ed66a4 \
  --export-python python3.11
```
