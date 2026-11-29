# Pass-selection sensitivity

Observer: real S3A ephemeris (6 file(s), 52561 epochs, 6.08 d coverage). Pointing model: `sky-fixed`. Targets: 800 km, RAANs 40/100/160, only inclination varies.

Search window: the full 6.03-day coverage of the real ephemeris (40 random draws per row).
Each draw selects N passes per target from all passes with range < 4000 km.

The default sweep uses the *first* N passes, which are clustered at nearly the same relative phase. This table asks what happens when the passes are a representative random sample instead.

## N = 3 passes per target

| target inclinations | median | p10 | p90 | min | max |
|---|---|---|---|---|---|
| all 98.6 | 0.197 | 0.086 | 0.437 | 0.047 | 0.618 |
| 98.6 / 85 / 70 | 0.183 | 0.097 | 0.416 | 0.025 | 0.632 |
| 98.6 / 70 / 50 | 0.168 | 0.081 | 0.413 | 0.015 | 0.642 |
| 98.6 / 60 / 20 | 0.181 | 0.085 | 0.411 | 0.039 | 0.634 |

## N = 8 passes per target

| target inclinations | median | p10 | p90 | min | max |
|---|---|---|---|---|---|
| all 98.6 | 0.110 | 0.046 | 0.258 | 0.007 | 0.441 |
| 98.6 / 85 / 70 | 0.115 | 0.050 | 0.239 | 0.031 | 0.462 |
| 98.6 / 70 / 50 | 0.108 | 0.050 | 0.239 | 0.034 | 0.463 |
| 98.6 / 60 / 20 | 0.116 | 0.050 | 0.236 | 0.034 | 0.448 |

## Reading

This is the same random-pass test run against the real observer ephemeris. Compare each median and range with the single spread selection quoted in the real-observer write-up: if that value sits inside the spread of draws, it is one sample and must not be read as a typical or best-case number.

