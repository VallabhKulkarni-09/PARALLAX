# Pass-selection sensitivity

Observer: real S3A ephemeris (6 file(s), 52561 epochs, 6.08 d coverage). Pointing model: `inertial-rotation`. Targets: 800 km, RAANs 40/100/160, only inclination varies.

Search window: the full 6.03-day coverage of the real ephemeris (40 random draws per row).
Each draw selects N passes per target from all passes with range < 4000 km.

The default sweep uses the *first* N passes, which are clustered at nearly the same relative phase. This table asks what happens when the passes are a representative random sample instead.

## N = 3 passes per target

| target inclinations | median | p10 | p90 | min | max |
|---|---|---|---|---|---|
| all 98.6 | 0.208 | 0.080 | 0.447 | 0.069 | 0.643 |
| 98.6 / 85 / 70 | 0.218 | 0.112 | 0.571 | 0.091 | 0.772 |
| 98.6 / 70 / 50 | 0.254 | 0.108 | 0.645 | 0.078 | 0.799 |
| 98.6 / 60 / 20 | 0.279 | 0.128 | 0.704 | 0.096 | 0.792 |

## N = 8 passes per target

| target inclinations | median | p10 | p90 | min | max |
|---|---|---|---|---|---|
| all 98.6 | 0.114 | 0.060 | 0.266 | 0.017 | 0.457 |
| 98.6 / 85 / 70 | 0.166 | 0.087 | 0.291 | 0.008 | 0.537 |
| 98.6 / 70 / 50 | 0.180 | 0.076 | 0.335 | 0.023 | 0.527 |
| 98.6 / 60 / 20 | 0.198 | 0.089 | 0.361 | 0.034 | 0.501 |

## Reading

These values use a non-baseline pointing model and must not be compared to the published sky-fixed headline without reporting the model name, attitude law, campaign, and random-draw band.

