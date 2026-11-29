<!-- run record
tool: tools/synthetic_studies.py geometry
commit: 3e85f4d2a489+dirty
generated_utc: 2026-11-29T11:08:05+00:00
observer: synthetic 814 km / 98.65°
-->

# Why some schedules separate timing from pointing

`g` is the timing column: the apparent sky motion of the target per second of clock error, in the per-observation east/north frame. A constant pointing bias can copy the mean of `g`, never its scatter, so for each axis `corr = |mean| / sqrt(scatter² + mean²)` with `scatter² = trace Cov(g)`.

| scenario | sampling | \|mean g\| (″/s) | scatter (″/s) | mean/scatter | predicted | Fisher |
|---|---|---|---|---|---|---|
| 1 target, 1 pass, 2 s arc | first N | 1035 | 3 | 322.90 | 1.0000 | 1.0000 |
| 1 target, 1 pass, 60 s arc | first N | 1023 | 90 | 11.40 | 0.9960 | 0.9960 |
| 1 target, 1 pass, 300 s arc | first N | 836 | 318 | 2.63 | 0.9324 | 0.9324 |
| 1 target, 3 passes, 60 s arc | first N | 752 | 239 | 3.15 | 0.9530 | 0.9530 |
| 3 targets, 3 passes, mixed incl. | first N | 424 | 1328 | 0.32 | 0.3033 | 0.3033 |
| 3 targets, 3 passes, all polar | first N | 1385 | 60 | 23.08 | 0.9991 | 0.9991 |
| 5 targets, 5 passes, mixed incl. | first N | 39 | 1484 | 0.03 | 0.0245 | 0.0245 |
| 1 target, 1 pass, 2 s arc | spread | 1035 | 3 | 322.90 | 1.0000 | 1.0000 |
| 1 target, 1 pass, 60 s arc | spread | 1023 | 90 | 11.40 | 0.9960 | 0.9960 |
| 1 target, 1 pass, 300 s arc | spread | 836 | 318 | 2.63 | 0.9324 | 0.9324 |
| 1 target, 3 passes, 60 s arc | spread | 764 | 238 | 3.21 | 0.9547 | 0.9547 |
| 3 targets, 3 passes, mixed incl. | spread | 554 | 999 | 0.55 | 0.4843 | 0.4843 |
| 3 targets, 3 passes, all polar | spread | 344 | 1369 | 0.25 | 0.2424 | 0.2424 |
| 5 targets, 5 passes, mixed incl. | spread | 209 | 1769 | 0.12 | 0.1033 | 0.1033 |

## Reading

Every row is decided by one ratio. Single passes and clustered first-N passes repeat almost the same sky motion, so the mean dominates the scatter and the correlation stays near 1. Spreading passes or adding targets raises the scatter. Inclination, node and relative speed act only through this scatter, which is why none of them worked as a standalone rule.
