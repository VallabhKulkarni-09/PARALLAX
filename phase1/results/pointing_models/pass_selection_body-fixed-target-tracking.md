# Pass-selection sensitivity

Observer: real S3A ephemeris (6 file(s), 52561 epochs, 6.08 d coverage). Pointing model: `body-fixed`. Targets: 800 km, RAANs 40/100/160, only inclination varies.

Search window: the full 6.03-day coverage of the real ephemeris (40 random draws per row).
Each draw selects N passes per target from all passes with range < 4000 km.

The default sweep uses the *first* N passes, which are clustered at nearly the same relative phase. This table asks what happens when the passes are a representative random sample instead.

## N = 3 passes per target

| target inclinations | median | p10 | p90 | min | max |
|---|---|---|---|---|---|
| all 98.6 | 0.603 | 0.367 | 0.704 | 0.197 | 0.790 |
| 98.6 / 85 / 70 | 0.624 | 0.340 | 0.718 | 0.191 | 0.834 |
| 98.6 / 70 / 50 | 0.626 | 0.320 | 0.711 | 0.192 | 0.831 |
| 98.6 / 60 / 20 | 0.641 | 0.321 | 0.726 | 0.196 | 0.847 |

## N = 8 passes per target

| target inclinations | median | p10 | p90 | min | max |
|---|---|---|---|---|---|
| all 98.6 | 0.527 | 0.387 | 0.639 | 0.281 | 0.725 |
| 98.6 / 85 / 70 | 0.507 | 0.362 | 0.651 | 0.269 | 0.717 |
| 98.6 / 70 / 50 | 0.505 | 0.359 | 0.651 | 0.269 | 0.707 |
| 98.6 / 60 / 20 | 0.518 | 0.365 | 0.665 | 0.276 | 0.719 |

## Reading

These values use a non-baseline pointing model and must not be compared to the published sky-fixed headline without reporting the model name, attitude law, campaign, and random-draw band.

