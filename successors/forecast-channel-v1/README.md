# EN03 forecast value at fixed accuracy

Version `en03/forecast-channel/1.0.0`. This version derives the minimum,
symmetric and maximum import gains for every binary accuracy from 50% to
100% at a half prior and 4 kW. It extends the accepted posterior result to
asymmetric report errors. It also gives the sharp lower and upper gains
for any finite report alphabet at the same classification accuracy.
[Proof](reference.md) · [Protocol](protocol.json) · [Findings](../../docs/results/2026/11-24/forecast-channel-findings.md)

Run the following with Python 3.11 or 3.12 from this directory.

```sh
python3 -B -m unittest discover -s tests/unit
python3 -B run.py replay study --freeze-sha256 21e41da2e308cfedf29c9d0e8a6464542c8b9a88965bf15653e240c48a866720 --study-sha256 92d0c1cd412c3228539af41b64aa18521b03841eac6862ee7aa94e7bc127109e
python3 -B run.py replay audit --freeze-sha256 21e41da2e308cfedf29c9d0e8a6464542c8b9a88965bf15653e240c48a866720 --study-sha256 92d0c1cd412c3228539af41b64aa18521b03841eac6862ee7aa94e7bc127109e --audit-sha256 3291c01716e91448f4e2bf936e6e5448c262f56d4f9628817aa0a0d21b7abc41
```

The range is conditional on the existing thermal graph, battery models, fixed
service and authored forecast probabilities. Forecast calibration and physical
qualification remain open. [Verification](../../docs/results/2026/11-24/forecast-channel-verification.json)
