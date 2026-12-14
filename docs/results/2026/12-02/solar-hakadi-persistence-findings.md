# TalTech string counts across continuous cutoff persistence

With the traced power floor, **105 strings at 1C and 55 at 2C**
remain the model minima for every equivalent persistence from
0 to 2 s. The screen retains the frozen 1,015 W requirement and
the witnessed 54.743999933 Wh stock, at 90% discharge conversion.
[Power and work source](../../../../../storage-density/docs/results/2026/12-02/hakadi-persistence-power-findings.md) ·
[Earlier demand certificate](solar-hakadi-continuous-cutoff-findings.md)

The proof uses seven adjacent duration intervals per rate. In each
interval a cutoff that meets power at the longer duration and work
at the shorter duration serves both endpoints and every intermediate
duration. For the adjacent smaller counts, two overlapping
voltage ranges exclude the whole domain. Below the power
barrier, even the optimistic power bound misses the requirement.
Above the work barrier, even the optimistic work bound falls
short. The work exclusion uses the necessary
50.379937 Wh solar stock bound. [Joined certificate](solar-hakadi-persistence-verification.json)

| Rate | Best bound over the eight tested durations | Candidate durations (equivalent ms) | Enclosure over all equivalent durations from 0 to 2 s |
|---|---:|---:|---:|
| 1C | 0.3184592–0.3184596% | 0, 1, 50, 100 | 0.3184592–0.4631813% |
| 2C | 0.1187905–0.1187909% | 1,000 | 0.1187905–0.1655337% |

The percentages bound the largest common derating of power and work.
The all-duration upper bounds combine optimistic endpoint resources,
so intermediate durations may still improve on the tested witnesses.
At 2C the 1 s witness exceeds the zero-persistence supremum of
0.1096690% by about 0.00912 percentage points. At the old critical
cutoffs and old derating factors the updated power bound falls below
1,015 W as soon as the persistence reaches the tested 1 ms.

The consumer recomputed the request and all count bounds using the
producer's verified artifacts and the earlier dispatch certificates.
The 13-file isolated replay reproduced the joined certificate and
rejected an altered receipt hash. This scope covers the reconstructed
static discharge model. Charging, converter matching and connected
pack response remain open.
[Request and proof](../../../../successors/solar-hakadi-persistence-v1/README.md) ·
[Verification](solar-hakadi-persistence-verification.json)

```sh
python3.12 -B tools/verify_solar_hakadi_persistence.py \
  docs/results/2026/12-02/solar-hakadi-persistence-verification.json \
  --export-python python3.11
```
