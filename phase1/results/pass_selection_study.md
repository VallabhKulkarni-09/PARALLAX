# Pass-selection sensitivity

Observer: synthetic circular, 814 km / 98.65°. Targets: 800 km, RAANs 40/100/160, only inclination varies.

Search window: 30 days. 40 random draws per row; each draw selects N passes per target from all passes with range < 4000 km.

The default sweep uses the *first* N passes, which are clustered at nearly the same relative phase. This table asks what happens when the passes are a representative random sample instead.

## N = 3 passes per target

| target inclinations | median | p10 | p90 | min | max |
|---|---|---|---|---|---|
| all 98.6 | 0.244 | 0.082 | 0.572 | 0.026 | 0.715 |
| 98.6 / 85 / 70 | 0.217 | 0.116 | 0.374 | 0.045 | 0.548 |
| 98.6 / 70 / 50 | 0.197 | 0.071 | 0.365 | 0.051 | 0.490 |
| 98.6 / 60 / 20 | 0.247 | 0.106 | 0.392 | 0.018 | 0.599 |

## N = 8 passes per target

| target inclinations | median | p10 | p90 | min | max |
|---|---|---|---|---|---|
| all 98.6 | 0.180 | 0.053 | 0.465 | 0.010 | 0.546 |
| 98.6 / 85 / 70 | 0.109 | 0.051 | 0.281 | 0.033 | 0.406 |
| 98.6 / 70 / 50 | 0.114 | 0.053 | 0.251 | 0.025 | 0.362 |
| 98.6 / 60 / 20 | 0.107 | 0.043 | 0.229 | 0.001 | 0.351 |

## Reading

Under random pass selection the inclination sets overlap heavily. At three passes the medians are all ~0.2 with ranges spanning roughly 0.02-0.7. At eight passes the diverse sets are modestly better (medians ~0.11) than the all-polar set (~0.18), but the ranges still overlap. This is nothing like the first-N gap (all-polar ~1.0 versus diverse 0.15-0.39).

Conclusion: the first-N result is a sampling artifact. Inclination diversity may give a weak improvement at high pass counts, but it is not the first-order driver, and it cannot be relied on as a design rule.

