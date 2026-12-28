# Cutoff grids compared with both TalTech capacity bounds

The [fixed-cutoff study](../solar-hakadi-fixed-cutoff-v1/README.md)
tests against the best archived dispatch witness. This successor
also tests against the necessary stock bound. It joins the maximum
robust EN-02 work at each rate, fixed grid, count and error radius
to the same EN-01 solar dispatch capacity bracket.
[TalTech data](https://data.taltech.ee/records/6hayh-x0h25) ·
[Cell producer method](../../../storage-density/successors/hakadi-grid-stock-v1/README.md)

A count is sufficient when its stock lower bound meets the solar
witness. It is excluded when its stock upper bound falls below
even the necessary dispatch capacity. Intermediate cases retain a
stock-saving interval relative to the witness, which states the
reduction needed to resolve them with a better dispatch. Earlier
smaller-count exclusion certificates remain valid within these
more restricted grid and offset scenarios.

The join scales each series string's terminal work and power by
the integer parallel count and the fixed discharge efficiency.
It replays with JSON artifacts from the solar and storage owners.
The result pertains to the registered reconstructed discharges and
the archived TalTech service requirements. Physically connected
behavior and causal dispatch require separate validation.
