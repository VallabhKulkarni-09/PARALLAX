# Window span vs pass spread

Observer: synthetic 814 km / 98.65°. Targets: 800 km, RAANs 40/100/160. Passes per target: 3. Centroid sigma: 0.2 arcsec.

`first` and `last` are clustered; `spread` spaces the same number of passes across the campaign window. `sample span` is the time between the first and last selected pass, in days.

## all 98.6

| campaign window (d) | first: corr | first: span | spread: corr | spread: span | last: corr | last: span |
|---|---|---|---|---|---|---|
| 1 | 0.998 | 0.07 | 0.954 | 0.98 | 0.924 | 0.07 |
| 3 | 0.998 | 0.07 | 0.906 | 2.98 | 0.847 | 1.19 |
| 7 | 0.998 | 0.07 | 0.868 | 6.98 | 0.726 | 5.19 |
| 15 | 0.998 | 0.07 | 0.614 | 14.98 | 0.166 | 13.19 |
| 30 | 0.998 | 0.07 | 0.273 | 29.96 | 0.766 | 4.17 |

## 98.6 / 70 / 50

| campaign window (d) | first: corr | first: span | spread: corr | spread: span | last: corr | last: span |
|---|---|---|---|---|---|---|
| 1 | 0.384 | 0.07 | 0.050 | 0.98 | 0.198 | 0.07 |
| 3 | 0.384 | 0.07 | 0.094 | 2.98 | 0.138 | 1.19 |
| 7 | 0.384 | 0.07 | 0.248 | 6.98 | 0.221 | 5.19 |
| 15 | 0.384 | 0.07 | 0.228 | 14.98 | 0.208 | 13.19 |
| 30 | 0.384 | 0.07 | 0.326 | 29.96 | 0.211 | 4.17 |

## Which variable tracks `max_corr`?

Pearson correlation across all configurations (both target sets, all windows, all modes):

- `max_corr` vs sample span: **-0.329**
- `max_corr` vs campaign window: **-0.116**

Reading: the clustered (`first`) rows are the control. Their sample span stays at ~0.07 d at every campaign window, and their `max_corr` is flat (0.998 for the polar set, 0.384 for the diverse set). So a longer campaign window alone does nothing; the observations must actually be separated in time. That rules out "baseline length" as a sufficient explanation.

But the sample span is not a clean driver either. The polar set improves strongly as the sample span grows (0.954 -> 0.273), while the diverse set moves the other way (0.050 -> 0.326). The random-pass distribution for the diverse set at 30 d spans 0.07-0.37 (p10-p90), so the apparent worsening is within selection noise. The two sets respond differently because the polar set evolves slowly relative to the observer and needs a long baseline to sample new geometry, whereas the diverse set already samples it quickly. Longer baselines can also pick lower-quality passes, which trades against direction diversity.

Conclusion: neither the campaign window, nor "spread" as such, nor a simple sample-baseline scalar is a universal driver. The relevant quantity is the range of relative observer-target geometry sampled, and its effect depends on how fast that geometry evolves (the orbital differences). Single selections are noisy, so quote distributions, not one number. This is a reason to keep the mechanism open, not to adopt a new design rule.

