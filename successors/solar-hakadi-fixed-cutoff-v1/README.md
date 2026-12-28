# Fixed cutoff tolerance for the TalTech buffer

This analysis holds the TalTech AC requirement and the
[Hakadi trace model](../../../storage-density/successors/hakadi-fixed-cutoff-band-v1/README.md)
fixed. It asks for one programmed cutoff per rate and string
count across the entire 0–2 s equivalent timer interval. It
measures how much additional common threshold error fits after
the original ±25 mV independent cell offsets and 50 mAh initial
imbalance. The same count and cutoff must serve every tested
timer duration and common offset.

Each producer band consists of an inner closed interval and an
outer open interval. The certified inner interval goes from
the lowest proved power-admissible cutoff at the longest timer
to the highest proved work-admissible cutoff at the shortest
timer. Strict failure probes define the outer boundary. For a
fixed cutoff the admissible symmetric offset is the smaller
distance to the two endpoints. The continuous choice uses the
midpoint. The discrete study checks every cutoff that is an
integer multiple of the requested grid step within the domain.

The consumer verifies voltage, power and work units and reads
only versioned producer artifacts. It checks the bounds against
the prior dispatch and records whether the original count or one
additional string certifies each registered tolerance. The
discrete result concerns the witnessed stock target. A rejection
at that target leaves open a different dispatch that uses less
stock. Connected pack validation and converter matching are open.
