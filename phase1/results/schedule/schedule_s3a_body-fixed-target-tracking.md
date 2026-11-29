<!-- run record
tool: tools/schedule.py
commit: 3e85f4d2a489+dirty
generated_utc: 2026-11-29T11:45:00+00:00
observer: real S3A, 6 file(s), 6.08 d
window_days: 6.033
passes: [3, 8]
draws: 40
seeds: 0..39
sigma_arcsec: 0.2
objective: corr
pointing_model: body-fixed-target-tracking
arc: 60 s, 20 obs
input: S3A_OPER_AUX_POEORB_POD__20261123T074830_V20261028T215942_20261029T235942_DGNS.EOF sha256=361f45ae67afaa6f3ed2617fe1597775edbe914e4e056a2749489e77fe30d795
input: S3A_OPER_AUX_POEORB_POD__20261124T074955_V20261029T215942_20261030T235942_DGNS.EOF sha256=d8613bfce1efe6beb9df5eb866c976ac67caac136b5073b7bf25379f2a19129f
input: S3A_OPER_AUX_POEORB_POD__20261125T075010_V20261030T215942_20261031T235942_DGNS.EOF sha256=239b572861535be82d8519e3829fffe452d96ba114ddf2b8c82728bedc8a514d
input: S3A_OPER_AUX_POEORB_POD__20261126T074926_V20261031T215942_20261101T235942_DGNS.EOF sha256=93e4a6888a4b35833f44250d0e6e73ed4c2dc7701405adf0490f833f0f948b3e
input: S3A_OPER_AUX_POEORB_POD__20261127T074925_V20261101T215942_20261102T235942_DGNS.EOF sha256=21efef52201bc085d885c2644c84222be3e87c47c686845fa837f329ae6ecbaa
input: S3A_OPER_AUX_POEORB_POD__20261128T074932_V20261102T215942_20261103T235942_DGNS.EOF sha256=28684c48ef11c01e74c778b34d54f48dac0badd23a9848bae6dbceef0b500827
-->

# Optimised versus random pass schedules

Observer: real S3A, 6 file(s), 6.08 d. Targets: 800 km, RAANs 40/100/160, inclination varies. Pointing model: `body-fixed-target-tracking`. Objective: minimise `corr`.

Random columns use the same pass lists and seeds as `pass_selection_study.py`. `opt (sum)` is the scheduler's own score from summed per-pass Fisher matrices; `opt (Fisher)` re-checks it with the full analysis. `pct` is the percentage of random draws that are worse than the optimised schedule.

## N = 3 passes per target

| target inclinations | random median | p10 | p90 | opt (sum) | opt (Fisher) | pct | σ_dt random median (µs) | σ_dt opt (µs) |
|---|---|---|---|---|---|---|---|---|
| all 98.6 | 0.603 | 0.367 | 0.704 | 0.130 | 0.130 | 100 | 5.7 | 1.1 |
| 98.6 / 85 / 70 | 0.624 | 0.340 | 0.718 | 0.132 | 0.132 | 100 | 6.2 | 1.1 |
| 98.6 / 70 / 50 | 0.626 | 0.320 | 0.711 | 0.135 | 0.135 | 100 | 6.3 | 1.1 |
| 98.6 / 60 / 20 | 0.641 | 0.321 | 0.726 | 0.139 | 0.139 | 100 | 6.3 | 1.2 |

Chosen pass epochs (hours after window start, per target):

- all 98.6: t0:0.4/88.8/89.6, t1:142.6/143.4/144.3, t2:81.2/82.9/83.7
- 98.6 / 85 / 70: t0:0.4/88.8/89.6, t1:115.7/116.6/117.4, t2:74.8/76.5/77.3
- 98.6 / 70 / 50: t0:0.4/88.8/89.6, t1:77.1/77.9/78.8, t2:76.5/78.2/79.0
- 98.6 / 60 / 20: t0:0.4/88.8/89.6, t1:50.2/51.0/51.9, t2:91.7/92.5/94.2

## N = 8 passes per target

| target inclinations | random median | p10 | p90 | opt (sum) | opt (Fisher) | pct | σ_dt random median (µs) | σ_dt opt (µs) |
|---|---|---|---|---|---|---|---|---|
| all 98.6 | 0.527 | 0.387 | 0.639 | 0.151 | 0.151 | 100 | 2.8 | 1.0 |
| 98.6 / 85 / 70 | 0.507 | 0.362 | 0.651 | 0.154 | 0.154 | 100 | 2.9 | 1.0 |
| 98.6 / 70 / 50 | 0.505 | 0.359 | 0.651 | 0.158 | 0.158 | 100 | 2.9 | 1.0 |
| 98.6 / 60 / 20 | 0.518 | 0.365 | 0.665 | 0.164 | 0.164 | 100 | 3.0 | 1.0 |

Chosen pass epochs (hours after window start, per target):

- all 98.6: t0:0.4/1.3/2.1/3.0/3.8/88.8/89.6/90.4, t1:138.4/139.2/140.1/140.9/141.8/142.6/143.4/144.3, t2:76.1/77.8/79.5/80.4/81.2/82.0/82.9/83.7
- 98.6 / 85 / 70: t0:0.4/1.3/2.1/3.0/3.8/88.8/89.6/90.4, t1:111.5/112.4/113.2/114.0/114.9/115.7/116.6/117.4, t2:71.4/72.3/73.1/74.0/74.8/75.6/76.5/77.3
- 98.6 / 70 / 50: t0:0.4/1.3/2.1/3.0/3.8/88.8/89.6/90.4, t1:72.9/73.7/74.6/75.4/76.2/77.1/77.9/78.8, t2:73.1/74.0/74.8/75.7/76.5/77.4/78.2/79.0
- 98.6 / 60 / 20: t0:0.4/1.3/2.1/3.0/3.8/88.8/89.6/90.4, t1:46.0/46.8/47.7/48.5/49.3/50.2/51.0/51.9, t2:86.6/88.3/89.2/90.0/90.8/91.7/92.5/94.2

## Reading

The optimised value is a property of exact orbits. In a real campaign the chosen passes still carry orbit, attitude and distortion error, so treat the gap to the random median as the scheduling headroom, not as a guaranteed accuracy.
