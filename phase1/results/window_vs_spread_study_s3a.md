# Window span vs pass spread

Observer: real S3A ephemeris (6 file(s), 52561 epochs, 6.08 d coverage). Targets: 800 km, RAANs 40/100/160. Passes per target: 3. Centroid sigma: 0.2 arcsec.

`first` and `last` are clustered; `spread` spaces the same number of passes across the campaign window. `sample span` is the time between the first and last selected pass, in days.

## all 98.6

| campaign window (d) | first: corr | first: span | spread: corr | spread: span | last: corr | last: span |
|---|---|---|---|---|---|---|
| 1 | 0.338 | 0.07 | 0.201 | 0.98 | 0.074 | 0.07 |
| 2 | 0.338 | 0.07 | 0.146 | 1.96 | 0.323 | 0.07 |
| 3 | 0.338 | 0.07 | 0.032 | 2.98 | 0.421 | 0.07 |
| 4 | 0.338 | 0.07 | 0.244 | 3.96 | 0.384 | 0.56 |
| 5 | 0.338 | 0.07 | 0.187 | 4.98 | 0.573 | 1.58 |
| 6 | 0.338 | 0.07 | 0.097 | 5.96 | 0.586 | 2.56 |

## 98.6 / 70 / 50

| campaign window (d) | first: corr | first: span | spread: corr | spread: span | last: corr | last: span |
|---|---|---|---|---|---|---|
| 1 | 0.141 | 0.08 | 0.216 | 0.98 | 0.276 | 0.10 |
| 2 | 0.141 | 0.08 | 0.283 | 1.98 | 0.387 | 0.09 |
| 3 | 0.141 | 0.08 | 0.308 | 2.98 | 0.421 | 0.10 |
| 4 | 0.141 | 0.08 | 0.145 | 3.96 | 0.393 | 0.77 |
| 5 | 0.141 | 0.08 | 0.043 | 4.98 | 0.616 | 1.78 |
| 6 | 0.141 | 0.08 | 0.077 | 5.96 | 0.665 | 2.76 |

## Which variable tracks `max_corr`?

Pearson correlation across all configurations (both target sets, all windows, all modes):

- `max_corr` vs sample span: **-0.232**
- `max_corr` vs campaign window: **+0.206**

Reading: the clustered (`first`/`last`) rows are the control. If their `max_corr` stays high while their sample span stays short at every campaign window, then a longer window alone does nothing and the observations must actually be separated in time. If the spread rows track their sample span, the baseline covered by the sample is what matters. The correlation numbers above summarise which variable tracks `max_corr` across this real-observer window. Single selections are noisy, so treat individual cells as draws, not as typical values.

Conclusion: neither the campaign window, nor "spread" as such, nor a simple sample-baseline scalar is a universal driver. The relevant quantity is the range of relative observer-target geometry sampled, and its effect depends on how fast that geometry evolves (the orbital differences). Single selections are noisy, so quote distributions, not one number. This is a reason to keep the mechanism open, not to adopt a new design rule.

