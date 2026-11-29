# Phase 1 observability sweep

Synthetic circular orbits; observer at Sentinel-3A altitude/inclination (814 km, 98.65 deg); centroid sigma = 0.20 arcsec per axis.

`kappa_raw` mixes seconds and radians and is **not** unit-invariant. `kappa_scaled` uses the scale vector (1 ms, 0.2 arcsec, 0.2 arcsec). `max_corr` is the scale-invariant headline: values near 1 mean the timing bias and a pointing component are degenerate.

**Scope:** these are synthetic-observer results, and the multi-pass rows depend strongly on pass selection. The apparent inclination advantage below is a first-N pass-clustering artifact: it disappears under spread sampling (see the pass-sampling control) and is absent for the real-observer proxy and the real Sentinel-3A gate (`real_observer_cryosat2.md`, `real_observer_s3a.md`). Treat the inclination column as history, not a design rule.

| scenario | obs | targets | passes | v_rel (km/s) | rank | kappa_raw | kappa_scaled | max corr | CRLB dt (ms) | CRLB point (arcsec) |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 target, 1 pass, 2 s arc | 10 | 1 | 1 | 7.69 | 3 | 4.14e+09 | 2.84e+06 | 1 | 19.74 | 20.42 |
| 1 target, 1 pass, 60 s arc | 20 | 1 | 1 | 7.69 | 3 | 5.28e+06 | 3.51e+03 | 0.996 | 0.4984 | 0.5136 |
| 1 target, 1 pass, 300 s arc | 40 | 1 | 1 | 7.66 | 3 | 4.22e+05 | 163 | 0.9324 | 0.09956 | 0.09448 |
| 1 target, 3 passes, 60 s arc | 60 | 1 | 3 | 7.90 | 3 | 7.47e+05 | 181 | 0.953 | 0.1082 | 0.08922 |
| 3 targets, 3 passes, mixed incl. | 180 | 3 | 9 | 10.66 | 3 | 2.41e+04 | 50.5 | 0.3033 | 0.01123 | 0.02161 |
| 3 targets, 3 passes, all polar | 180 | 3 | 9 | 12.75 | 3 | 1.18e+07 | 2.52e+04 | 0.9991 | 0.2484 | 0.3447 |
| 5 targets, 5 passes, mixed incl. | 500 | 5 | 25 | 11.94 | 3 | 1.93e+04 | 51.8 | 0.02452 | 0.006028 | 0.01265 |

## Inclination-only control (3 targets, same altitude, first N passes)

Historical control. The spread-pass comparison is in the pass-sampling section below; the first-N gap here is the artifact.

| inclinations (deg) | v_rel (km/s) | rank | kappa_scaled | max corr |
|---|---|---|---|---|
| all 98.6 | 10.40 | 3 | 1.07e+04 | 0.998 |
| 98.6 / 85 / 70 | 10.42 | 3 | 243 | 0.3905 |
| 98.6 / 70 / 50 | 10.49 | 3 | 66.5 | 0.3841 |
| 98.6 / 60 / 20 | 10.10 | 3 | 28.2 | 0.1464 |

## Pass-sampling control

The sweep above uses the **first N passes** of a repeating orbit. Those passes occur at nearly the same relative phase, so the timing signature is nearly fixed across them. Selecting passes **spread across the window** instead samples many relative phases. Same scenarios, same observer, only the pass selection changes.

| scenario | max corr, first N | max corr, spread | obs (spread) |
|---|---|---|---|
| mixed incl. (default) | 0.3033 | 0.4843 | 180 |
| all polar (default) | 0.9991 | 0.2424 | 180 |
| controlled all 98.6 | 0.9980 | 0.2734 | 180 |
| controlled 98.6 / 85 / 70 | 0.3905 | 0.2575 | 180 |
| controlled 98.6 / 70 / 50 | 0.3841 | 0.3264 | 180 |
| controlled 98.6 / 60 / 20 | 0.1464 | 0.1113 | 180 |

This is the key control. Spreading the passes removes the apparent inclination advantage: the all-polar set falls from ~1.0 to ~0.24 and becomes *better* than the mixed set. The earlier inclination result was therefore confounded with first-N pass clustering, not a robust geometric property.


## RAAN-only control (3 targets, fixed inclination)

Tests whether inclination specifically matters, or whether node diversity alone is enough at fixed inclination. For a polar orbit a node change rotates the plane by roughly the node change; for a 50 deg orbit only by dOmega*sin(i).

| case | v_rel (km/s) | rank | kappa_scaled | max corr |
|---|---|---|---|---|
| inc 98.6, RAAN 40/40/40 | 5.11 | 3 | 8.35e+03 | 0.9977 |
| inc 98.6, RAAN 40/70/100 | 8.36 | 3 | 1.26e+04 | 0.9983 |
| inc 98.6, RAAN 40/130/220 | 10.87 | 3 | 8.99e+03 | 0.9975 |
| inc 50.0, RAAN 40/130/220 | 11.86 | 3 | 288 | 0.9573 |

## Own-position error injection (mixed scenario)

A constant observer offset along (1,1,1) is injected into the *truth* only; the estimator uses the nominal observer. Reported bias is what the estimator would attribute to timing/pointing if own-position error were unmodelled. This is a deterministic sensitivity test: no centroid noise is added, so the linear scaling with offset is exact, not noise-averaged.

| offset (m) | dt bias (ms) | pointing bias (arcsec) | residual RMS (arcsec) |
|---|---|---|---|
| 0 | 0.0000 | 0.0000 | 0.0000 |
| 1 | -0.0194 | 0.0714 | 0.0608 |
| 5 | -0.0967 | 0.3570 | 0.3042 |
| 10 | -0.1934 | 0.7141 | 0.6084 |

### Offset-direction sensitivity (5 m)

The (1,1,1) direction above is one ray through a 3-D sensitivity, not the worst case. Sweeping the direction at fixed magnitude:

| direction | dt bias (ms) | pointing bias (arcsec) | residual RMS (arcsec) |
|---|---|---|---|
| +x | -0.1050 | 0.0729 | 0.3331 |
| -x | 0.1050 | 0.0729 | 0.3331 |
| +y | -0.0624 | 0.1508 | 0.2917 |
| -y | 0.0624 | 0.1508 | 0.2917 |
| +z | -0.0005 | 0.5516 | 0.1180 |
| -z | 0.0005 | 0.5516 | 0.1180 |
| (1,1,1) | -0.0967 | 0.3570 | 0.3042 |
| (1,-1,1) | -0.0249 | 0.2073 | 0.2439 |

Worst case over all unit directions at 5 m: timing 0.1222 ms; pointing 0.5723 arcsec. The split is strongly direction-dependent, and the residual is not monotonic with the pointing bias: a +z offset is absorbed almost entirely as pointing (largest pointing bias, smallest residual).

Excess residual therefore flags *something* unmodelled, not own-position error specifically; a mis-specified distortion term or noise model would do the same. It is a detectability result, not a diagnosis.


## Noise study (3 targets, 3 passes, mixed incl.)

| sigma (arcsec) | CRLB dt (ms) | CRLB pointing (arcsec) |
|---|---|---|
| 0.1 | 0.005613 | 0.01081 |
| 0.2 | 0.01123 | 0.02161 |
| 0.5 | 0.02807 | 0.05403 |

## Injection recovery (3 targets, 3 passes, mixed incl.)

| parameter | injected | recovered | error | CRLB 1-sigma |
|---|---|---|---|---|
| dt (ms) | 8.0000 | 7.9987 | -0.0013 | 0.0112 |
| east point (arcsec) | 0.7000 | 0.6948 | -0.0052 | 0.0156 |
| north point (arcsec) | -0.4000 | -0.3995 | 0.0005 | 0.0149 |
