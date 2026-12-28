# TalTech recharge timing under correlated error

The two voltage endpoints at 4.06035 and 4.0760 V per cell give identical conservative ranges for the admissible timing radius. Lower endpoints admit a witness, upper endpoints are excluded. The 83 two-cell strings, 149 mAh opening allowance, 54.302 Wh AC stock requirement (rounded) and 1 W terminal reserve match the fixed-pair study.

| Common fraction interval | Lower (ms) | Upper (ms) |
| --- | ---: | ---: |
| 25–50% | 15.7471 | 15.76 |
| 50–75% | 15.75 | 15.96 |
| 75–100% | 15.95 | 16.42 |

At 100% common error the endpoint bracket narrows to 16.41–16.42 ms. The two 25% direct searches remain unresolved between 15.74 and 15.81 ms. The sharper interval uses the earlier fixed-pair witness and the 50% exclusion transferred by set inclusion. It does not resolve a direct 15.75 ms search.

The initial [seal refusal](../../../../successors/solar-hakadi-retimed-clock-v1/first-refusal.json) compared the same 1 W reserve encoded as a string and an integer. The [successor](../../../../successors/solar-hakadi-retimed-clock-v1.0.1/) compares exact rational values. The [receipt](solar-hakadi-retimed-clock-verification.json) covers isolated replay on Python 3.12.14, audit on 3.11.16 and two invalid hash controls. Only producer JSON entered the temporary export. The source archives and pre-existing verifier helpers remain local dependencies for the complete check.

Run `python3.12 -B studies/EN-03/check_handoff.py` from the repository root to verify the portable result hashes and independently derive all eight endpoint and three band bounds from recorded evidence. To repeat the complete source transfer with both original archives and the historical EN-03 tools available, use

```sh
python3.12 -B tools/verify_solar_hakadi_retimed_clock_1_0_1.py \
  --freeze-sha256 6f167c92b9a0d0317e1ab221af42b6bc8cd6a01b4de49eca546ba874206388c9 \
  --study-sha256 14e381516f37bdd9b33cd5dcf5c423e2264af7896e9d468bcd74f723005ad8b7 \
  --replay-python python3.12 --audit-python python3.11
```

This comparison uses interpolated archive traces. Simultaneous cell behavior, hardware performance and charging safety remain outside this result.
