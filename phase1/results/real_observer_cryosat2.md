# Real-LEO observer proxy: CryoSat-2

**Status: proxy check, not the Sentinel-3A gate.** Sentinel-3A precise orbits
(`S3A_OPER_AUX_POEORB_*.EOF`) require a Copernicus Data Space account and are not
available anonymously. The Sentinel-3A gate has since been run on user-supplied
files; see `real_observer_s3a.md`. CryoSat-2 is used here because ESA's
Navigation Support Office serves its precise SP3 files with no login:

```
https://navigation-office.esa.int/products/cryosat2/261004.cs2.v4.sp3.gz
```

CryoSat-2 is a real LEO at ~717 km and 92.0° inclination (osculating: a = 7085 km,
i = 91.90°, RAAN = 303.4°, e = 0.0005). It is close to Sentinel-3A in altitude
(814 km) but not in inclination (98.65°), so it is a real-dynamics check, not an
orbit match. The target orbits remain synthetic.

## Data

- 30 daily SP3 files, 2026-10-04 to 2026-11-02 (MJD-name `261004`–`261102`).
- Satellite ID `L12`; 43,221 epochs at 60 s; velocities present.
- GCRS check: |r| ≈ 7091 km, |v| ≈ 7.498 km/s.

## Default scenarios

Both samplings are shown because pass selection is a first-order variable (see
`README.md`, Finding 0). "first N" = the first three passes of each target;
"spread" = three passes selected evenly across the 30-day window.

| scenario | obs | max_corr, first N | max_corr, spread | CRLB dt (ms, spread) |
|---|---|---|---|---|
| 1 target, 1 pass, 2 s arc | 10 | 1.0000 | 1.0000 | 56.2 |
| 1 target, 1 pass, 60 s arc | 20 | 0.9993 | 0.9993 | 1.32 |
| 1 target, 1 pass, 300 s arc | 40 | 0.9664 | 0.9664 | 0.148 |
| 1 target, 3 passes, 60 s arc | 60 | 0.8248 | 0.7133 | 0.0380 |
| 3 targets, 3 passes, mixed incl. | 180 | 0.5469 | 0.4813 | 0.0143 |
| 3 targets, 3 passes, all polar | 180 | 0.5739 | 0.4522 | 0.0110 |
| 5 targets, 5 passes, mixed incl. | 500 | 0.5062 | 0.0924 | 0.00379 |

The default "mixed incl." set also varies altitude (700–1490 km) and RAAN, so it
is not a clean inclination test. Note that even here the polar set is not worse
than the mixed set.

## Controlled inclination study (targets all 800 km, RAANs 40/100/160)

Same observer window, same target altitude, same target nodes; only inclination
varies.

| target inclinations | obs | max_corr, first N | max_corr, spread |
|---|---|---|---|
| all 98.6° | 180 | 0.1390 | 0.3670 |
| 98.6 / 85 / 70° | 180 | 0.1853 | 0.3157 |
| 98.6 / 70 / 50° | 180 | 0.1324 | 0.3451 |
| 98.6 / 60 / 20° | 180 | 0.1032 | 0.3306 |

Neither sampling shows an inclination advantage. Under spread sampling the real
observer is flat at 0.32–0.37 across all four sets.

### Target-node phase sweep (first 3 passes)

Rotate all three target RAANs by a common offset `δ`, keeping their 60° spacing:

| δ | all 98.6° | 98.6 / 70 / 50° |
|---|---|---|
| 0° | 0.1390 | 0.1324 |
| 30° | 0.3677 | 0.3855 |
| 60° | 0.6240 | 0.7674 |
| 90° | 0.4797 | 0.5863 |
| 120° | 0.1940 | 0.3570 |
| 150° | 0.2910 | 0.2567 |

The ordering flips with the target-node phase. The all-polar set spans
0.14–0.62; the diverse set spans 0.13–0.77.

### Pass-sampling sensitivity

| δ | all 98.6° (3 spread) | 98.6/70/50° (3 spread) | all 98.6° (8 spread) | 98.6/70/50° (8 spread) |
|---|---|---|---|---|
| 0° | 0.4108 | 0.3239 | 0.4488 | 0.5117 |
| 30° | 0.4366 | 0.4461 | 0.2977 | 0.3352 |
| 60° | 0.4826 | 0.5424 | 0.2292 | 0.0776 |
| 90° | 0.4558 | 0.4388 | 0.5826 | 0.2551 |

Spreading reduces the first-pass cluster effect but does not produce a robust
ordering. The all-polar set spans 0.23–0.58 and the diverse set 0.08–0.51 over
the same configurations; they overlap.

## Is this "real dynamics" or just the observer's elements?

A synthetic circular observer placed at the CryoSat-2 elements (707 km, 91.90°,
RAAN 303.4°) reproduces the real observer's flat, spread-sampled result:

| target inclinations | real CryoSat-2, spread | synthetic at CS2 elements, spread |
|---|---|---|
| all 98.6° | 0.3670 | 0.2578 |
| 98.6 / 85 / 70° | 0.3157 | 0.2590 |
| 98.6 / 70 / 50° | 0.3451 | 0.3139 |
| 98.6 / 60 / 20° | 0.3306 | 0.2134 |

So the flat result is explained by the observer's node/altitude plus spread
sampling, not by a failure of the synthetic dynamics. Real perturbations are not
required to explain it.

## Synthetic comparison at the same altitude

Observer: synthetic circular, 814 km / 98.65°, RAAN 0. Targets: 800 km.

| target inclinations | first N | spread |
|---|---|---|
| all 98.6° | 0.9980 | 0.2734 |
| 98.6 / 85 / 70° | 0.3905 | 0.2575 |
| 98.6 / 70 / 50° | 0.3841 | 0.3264 |
| 98.6 / 60 / 20° | 0.1464 | 0.1113 |

The "clean gap" exists only in the first-N column, and it collapses when the
passes are spread. This is the pass-selection artifact, not an orbital property.

## Observer-node interaction (synthetic, first N, targets 800 km)

| target set | node 0° | 30° | 60° | 90° | 120° | 150° | median |
|---|---|---|---|---|---|---|---|
| all 98.6° | 0.9993 | 0.9987 | 0.9944 | 0.7517 | 0.9867 | 0.7623 | 0.9906 |
| 98.6 / 85 / 70° | 0.3905 | 0.3576 | 0.4001 | 0.2921 | 0.1454 | 0.4161 | 0.3740 |
| 98.6 / 70 / 50° | 0.3841 | 0.4724 | 0.2660 | 0.1147 | 0.3701 | 0.2714 | 0.3207 |
| 98.6 / 60 / 20° | 0.1464 | 0.2895 | 0.0587 | 0.1106 | 0.1839 | 0.1524 | 0.1494 |
| mixed 49.8/70/98.6° | 0.4039 | 0.2757 | 0.4628 | 0.0420 | 0.3005 | 0.3230 | 0.3118 |

This table also uses first-N sampling; the apparent ordering is the same
artifact. It is a sensitivity check on the absolute value, not evidence for an
inclination ranking.

## What this means

1. **The single-pass results are robust.** 2 s is perfectly degenerate; 300 s is
   still ~0.93. This does not depend on pass sampling.
2. **The inclination effect is not real.** It exists only under first-N pass
   clustering in the synthetic model, disappears under spread sampling, and is
   absent for the real observer. A random-pass study on the synthetic observer
   (`pass_selection_study.md`) confirms the sets overlap: at 3 passes the
   medians are 0.20–0.25 for every inclination set.
3. **What controls separability is the spread of relative observer–target
   geometry / timing directions across the schedule**, not any single orbital
   element. Pass phase is the most direct lever; inclination, node, and altitude
   offset are contributors, not drivers.
4. **Do not turn this into a design rule.** Neither "span inclinations" nor
   "spread nodes" is validated as a campaign rule.

## Caveats

1. **This is not Sentinel-3A.** Different inclination and altitude. The
   Sentinel-3A `.EOF` gate has since been run and is in `real_observer_s3a.md`;
   it reproduces the single-pass degeneracy and the inclination falsification.
2. **Targets are synthetic.** This validates the observer/geometry side, not a
   real target set.
3. **Absolute `max_corr` is configuration-dependent.** Node, altitude offset,
   observer inclination, and pass sampling all contribute.
4. **A single real window is one sample.** The 5-day window starting
   2026-10-29 gave different values from the 30-day window. Do not quote either
   as typical.
5. **CRLB is still formal.** No orbit error, attitude error, or distortion is
   included.
