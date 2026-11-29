<!-- run record
tool: tools/schedule.py
commit: 3e85f4d2a489+dirty
generated_utc: 2026-11-29T11:50:16+00:00
observer: real S3A, 6 file(s), 6.08 d
window_days: 6.033
passes: [3, 8]
draws: 40
seeds: 0..39
sigma_arcsec: 0.2
objective: corr
pointing_model: body-fixed-lvlh
arc: 60 s, 20 obs
input: S3A_OPER_AUX_POEORB_POD__20261123T074830_V20261028T215942_20261029T235942_DGNS.EOF sha256=361f45ae67afaa6f3ed2617fe1597775edbe914e4e056a2749489e77fe30d795
input: S3A_OPER_AUX_POEORB_POD__20261124T074955_V20261029T215942_20261030T235942_DGNS.EOF sha256=d8613bfce1efe6beb9df5eb866c976ac67caac136b5073b7bf25379f2a19129f
input: S3A_OPER_AUX_POEORB_POD__20261125T075010_V20261030T215942_20261031T235942_DGNS.EOF sha256=239b572861535be82d8519e3829fffe452d96ba114ddf2b8c82728bedc8a514d
input: S3A_OPER_AUX_POEORB_POD__20261126T074926_V20261031T215942_20261101T235942_DGNS.EOF sha256=93e4a6888a4b35833f44250d0e6e73ed4c2dc7701405adf0490f833f0f948b3e
input: S3A_OPER_AUX_POEORB_POD__20261127T074925_V20261101T215942_20261102T235942_DGNS.EOF sha256=21efef52201bc085d885c2644c84222be3e87c47c686845fa837f329ae6ecbaa
input: S3A_OPER_AUX_POEORB_POD__20261128T074932_V20261102T215942_20261103T235942_DGNS.EOF sha256=28684c48ef11c01e74c778b34d54f48dac0badd23a9848bae6dbceef0b500827
-->

# Optimised versus random pass schedules

Observer: real S3A, 6 file(s), 6.08 d. Targets: 800 km, RAANs 40/100/160, inclination varies. Pointing model: `body-fixed-lvlh`. Objective: minimise `corr`.

Random columns use the same pass lists and seeds as `pass_selection_study.py`. `opt (sum)` is the scheduler's own score from summed per-pass Fisher matrices; `opt (Fisher)` re-checks it with the full analysis. `pct` is the percentage of random draws that are worse than the optimised schedule.

## N = 3 passes per target

| target inclinations | random median | p10 | p90 | opt (sum) | opt (Fisher) | pct | σ_dt random median (µs) | σ_dt opt (µs) |
|---|---|---|---|---|---|---|---|---|
| all 98.6 | 0.080 | 0.048 | 0.104 | 0.012 | 0.012 | 100 | 4.8 | 2.6 |
| 98.6 / 85 / 70 | 0.089 | 0.054 | 0.118 | 0.008 | 0.008 | 100 | 4.9 | 2.4 |
| 98.6 / 70 / 50 | 0.093 | 0.059 | 0.126 | 0.007 | 0.007 | 100 | 4.9 | 2.4 |
| 98.6 / 60 / 20 | 0.097 | 0.063 | 0.140 | 0.005 | 0.005 | 100 | 4.9 | 2.3 |

Chosen pass epochs (hours after window start, per target):

- all 98.6: t0:97.2/103.9/107.3, t1:4.7/6.3/9.7, t2:9.7/11.4/13.1
- 98.6 / 85 / 70: t0:85.4/103.9/110.6, t1:4.7/9.7/14.8, t2:6.6/8.3/10.0
- 98.6 / 70 / 50: t0:70.3/85.4/102.2, t1:4.7/16.5/30.0, t2:13.4/15.1/31.9
- 98.6 / 60 / 20: t0:92.1/107.3/120.7, t1:4.8/6.5/8.1, t2:3.4/5.0/18.5

## N = 8 passes per target

| target inclinations | random median | p10 | p90 | opt (sum) | opt (Fisher) | pct | σ_dt random median (µs) | σ_dt opt (µs) |
|---|---|---|---|---|---|---|---|---|
| all 98.6 | 0.071 | 0.032 | 0.092 | 0.011 | 0.011 | 100 | 2.3 | 1.5 |
| 98.6 / 85 / 70 | 0.074 | 0.034 | 0.101 | 0.007 | 0.007 | 100 | 2.5 | 1.6 |
| 98.6 / 70 / 50 | 0.078 | 0.029 | 0.108 | 0.006 | 0.006 | 100 | 2.5 | 1.5 |
| 98.6 / 60 / 20 | 0.084 | 0.032 | 0.115 | 0.005 | 0.005 | 100 | 2.5 | 1.5 |

Chosen pass epochs (hours after window start, per target):

- all 98.6: t0:75.3/92.1/100.5/102.2/108.9/110.6/119.0/120.7, t1:3.0/4.7/6.3/8.0/9.7/11.4/14.7/16.4, t2:6.3/8.0/9.7/11.4/13.1/23.2/24.8/26.5
- 98.6 / 85 / 70: t0:70.3/90.4/102.2/107.3/108.9/110.6/120.7/144.3, t1:1.3/3.0/4.7/6.4/8.1/9.7/11.4/23.2, t2:3.3/5.0/6.6/8.3/10.0/30.2/31.9/33.6
- 98.6 / 70 / 50: t0:90.4/102.2/103.9/107.3/108.9/110.6/112.3/132.5, t1:1.4/3.1/11.5/13.2/14.8/26.6/28.3/41.8, t2:10.1/11.7/13.4/15.1/28.6/30.2/31.9/50.4
- 98.6 / 60 / 20: t0:70.3/90.4/100.5/102.2/107.3/108.9/110.6/112.3, t1:1.4/3.1/4.8/6.5/8.1/9.8/11.5/19.9, t2:1.7/3.4/5.0/16.8/18.5/32.0/33.6/48.8

## Reading

The optimised value is a property of exact orbits. In a real campaign the chosen passes still carry orbit, attitude and distortion error, so treat the gap to the random median as the scheduling headroom, not as a guaranteed accuracy.
