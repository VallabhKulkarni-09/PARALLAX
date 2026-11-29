# Pass-selection sensitivity

Observer: real S3A ephemeris (6 file(s), 52561 epochs, 6.08 d coverage). Pointing model: `body-fixed`. Targets: 800 km, RAANs 40/100/160, only inclination varies.

Search window: the full 6.03-day coverage of the real ephemeris (40 random draws per row).
Each draw selects N passes per target from all passes with range < 4000 km.

The default sweep uses the *first* N passes, which are clustered at nearly the same relative phase. This table asks what happens when the passes are a representative random sample instead.

## N = 3 passes per target

| target inclinations | median | p10 | p90 | min | max |
|---|---|---|---|---|---|
| all 98.6 | 0.080 | 0.048 | 0.104 | 0.023 | 0.129 |
| 98.6 / 85 / 70 | 0.089 | 0.054 | 0.118 | 0.021 | 0.182 |
| 98.6 / 70 / 50 | 0.093 | 0.059 | 0.126 | 0.020 | 0.210 |
| 98.6 / 60 / 20 | 0.097 | 0.063 | 0.140 | 0.020 | 0.274 |

## N = 8 passes per target

| target inclinations | median | p10 | p90 | min | max |
|---|---|---|---|---|---|
| all 98.6 | 0.071 | 0.032 | 0.092 | 0.019 | 0.108 |
| 98.6 / 85 / 70 | 0.074 | 0.034 | 0.101 | 0.019 | 0.113 |
| 98.6 / 70 / 50 | 0.078 | 0.029 | 0.108 | 0.019 | 0.118 |
| 98.6 / 60 / 20 | 0.084 | 0.032 | 0.115 | 0.015 | 0.127 |

## Reading

These values use a non-baseline pointing model and must not be compared to the published sky-fixed headline without reporting the model name, attitude law, campaign, and random-draw band.

