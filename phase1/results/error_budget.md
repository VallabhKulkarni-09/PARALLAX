<!-- run record
tool: tools/synthetic_studies.py budget
commit: 3e85f4d2a489+dirty
generated_utc: 2026-11-29T11:08:24+00:00
scenario: 3 targets, 3 passes, mixed incl., spread
observer: synthetic 814 km / 98.65°
-->

# Error budget for one LEO-to-LEO observation

Geometry: 3 targets, 3 passes, mixed incl., spread passes. Range 1348–3972 km (median 2414 km). Apparent target rate 1.01″ per ms of clock error (median; max 2.08).

## Line-of-sight error per observation

| source | size | median error (″) | worst in set (″) |
|---|---|---|---|
| clock bias | 1 ms | 1.0 | 2.1 |
| clock bias | 10 ms | 10.1 | 20.8 |
| clock bias | 100 ms | 100.5 | 207.7 |
| target ephemeris, cross-track | 1 m | 0.09 | 0.15 |
| target ephemeris, cross-track | 10 m | 0.85 | 1.53 |
| target ephemeris, cross-track | 100 m | 8.54 | 15.30 |
| own position, cross-track | 1 m | 0.09 | 0.15 |
| own position, cross-track | 10 m | 0.85 | 1.53 |
| attitude jitter | per frame | equals jitter | equals jitter |
| centroid noise (assumed) | 0.20″ | 0.20 | 0.20 |
| lens distortion | not modelled | — | — |

## Leakage into the fitted clock and pointing terms

Truth is generated with the offset; the fit uses the nominal orbits. No centroid noise is added, so the numbers are deterministic.

| error injected (5 m) | dt bias (ms) | pointing bias (″) | residual RMS (″) |
|---|---|---|---|
| target offset +x (all targets) | 0.1528 | 0.1275 | 0.2706 |
| target offset +y (all targets) | 0.0307 | 0.2046 | 0.2567 |
| target offset +z (all targets) | 0.0375 | 0.4480 | 0.1383 |
| own position, worst direction | 0.1222 | 0.5723 | — |

Attitude jitter that is random per frame adds to centroid noise. The timing bound scales with the total noise: 1″ of jitter on top of 0.20″ centroid noise raises σ_dt by ×5.1.

## Reading

At these ranges a clock bias of about 10 ms already gives ~10″ of error along track, which is the tens-of-arcseconds scale quoted in the README. Metre-level orbit error gives sub-arcsecond error. A tens-of-arcsecond discrepancy therefore points to a clock error of order 10 ms or a pointing error of the same angular size, which is the pair this project separates. Orbit error at the 5 m level biases the fitted clock by well under 1 ms.
