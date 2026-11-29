<!-- run record
tool: tools/schedule.py
commit: 3e85f4d2a489+dirty
generated_utc: 2026-11-29T11:55:05+00:00
observer: real S3A, 6 file(s), 6.08 d
window_days: 6.033
passes: [3, 8]
draws: 40
seeds: 0..39
sigma_arcsec: 0.2
objective: corr
pointing_model: inertial-rotation
arc: 60 s, 20 obs
input: S3A_OPER_AUX_POEORB_POD__20261123T074830_V20261028T215942_20261029T235942_DGNS.EOF sha256=361f45ae67afaa6f3ed2617fe1597775edbe914e4e056a2749489e77fe30d795
input: S3A_OPER_AUX_POEORB_POD__20261124T074955_V20261029T215942_20261030T235942_DGNS.EOF sha256=d8613bfce1efe6beb9df5eb866c976ac67caac136b5073b7bf25379f2a19129f
input: S3A_OPER_AUX_POEORB_POD__20261125T075010_V20261030T215942_20261031T235942_DGNS.EOF sha256=239b572861535be82d8519e3829fffe452d96ba114ddf2b8c82728bedc8a514d
input: S3A_OPER_AUX_POEORB_POD__20261126T074926_V20261031T215942_20261101T235942_DGNS.EOF sha256=93e4a6888a4b35833f44250d0e6e73ed4c2dc7701405adf0490f833f0f948b3e
input: S3A_OPER_AUX_POEORB_POD__20261127T074925_V20261101T215942_20261102T235942_DGNS.EOF sha256=21efef52201bc085d885c2644c84222be3e87c47c686845fa837f329ae6ecbaa
input: S3A_OPER_AUX_POEORB_POD__20261128T074932_V20261102T215942_20261103T235942_DGNS.EOF sha256=28684c48ef11c01e74c778b34d54f48dac0badd23a9848bae6dbceef0b500827
-->

# Optimised versus random pass schedules

Observer: real S3A, 6 file(s), 6.08 d. Targets: 800 km, RAANs 40/100/160, inclination varies. Pointing model: `inertial-rotation`. Objective: minimise `corr`.

Random columns use the same pass lists and seeds as `pass_selection_study.py`. `opt (sum)` is the scheduler's own score from summed per-pass Fisher matrices; `opt (Fisher)` re-checks it with the full analysis. `pct` is the percentage of random draws that are worse than the optimised schedule.

## N = 3 passes per target

| target inclinations | random median | p10 | p90 | opt (sum) | opt (Fisher) | pct | σ_dt random median (µs) | σ_dt opt (µs) |
|---|---|---|---|---|---|---|---|---|
| all 98.6 | 0.208 | 0.080 | 0.447 | 0.011 | 0.011 | 100 | 4.9 | 1.5 |
| 98.6 / 85 / 70 | 0.218 | 0.112 | 0.571 | 0.014 | 0.014 | 100 | 5.3 | 1.5 |
| 98.6 / 70 / 50 | 0.254 | 0.108 | 0.645 | 0.001 | 0.001 | 100 | 5.3 | 1.8 |
| 98.6 / 60 / 20 | 0.279 | 0.128 | 0.704 | 0.003 | 0.003 | 100 | 5.3 | 1.8 |

Chosen pass epochs (hours after window start, per target):

- all 98.6: t0:36.6/88.8/91.3, t1:142.6/143.4/144.3, t2:80.4/82.0/83.7
- 98.6 / 85 / 70: t0:36.6/88.8/91.3, t1:110.7/111.5/112.4, t2:74.8/76.5/77.3
- 98.6 / 70 / 50: t0:28.2/79.5/90.4, t1:4.7/43.4/70.3, t2:76.5/78.2/79.0
- 98.6 / 60 / 20: t0:52.6/88.8/94.6, t1:25.8/27.5/30.8, t2:38.7/90.8/92.5

## N = 8 passes per target

| target inclinations | random median | p10 | p90 | opt (sum) | opt (Fisher) | pct | σ_dt random median (µs) | σ_dt opt (µs) |
|---|---|---|---|---|---|---|---|---|
| all 98.6 | 0.114 | 0.060 | 0.266 | 0.000 | 0.000 | 100 | 2.3 | 1.8 |
| 98.6 / 85 / 70 | 0.166 | 0.087 | 0.291 | 0.003 | 0.003 | 100 | 2.6 | 2.0 |
| 98.6 / 70 / 50 | 0.180 | 0.076 | 0.335 | 0.000 | 0.000 | 100 | 2.6 | 1.4 |
| 98.6 / 60 / 20 | 0.198 | 0.089 | 0.361 | 0.013 | 0.013 | 100 | 2.6 | 1.9 |

Chosen pass epochs (hours after window start, per target):

- all 98.6: t0:12.2/37.5/39.1/72.8/88.8/106.4/108.1/119.9, t1:45.9/108.1/131.7/136.7/138.4/140.1/141.8/143.4, t2:10.5/64.4/76.1/77.8/79.5/81.2/82.0/83.7
- 98.6 / 85 / 70: t0:0.4/1.3/3.0/33.3/88.8/106.4/143.4/144.3, t1:102.3/110.7/112.4/114.0/114.9/115.7/116.6/117.4, t2:71.4/72.3/73.1/74.0/74.8/75.6/76.5/77.3
- 98.6 / 70 / 50: t0:0.4/1.3/2.1/77.8/88.8/90.4/138.4/143.4, t1:1.4/51.0/54.4/62.8/64.5/66.1/67.8/77.9, t2:0.8/1.6/3.3/5.0/15.1/30.2/77.4/79.0
- 98.6 / 60 / 20: t0:0.4/1.3/3.0/36.6/88.8/100.5/143.4/144.3, t1:8.1/46.8/47.7/48.5/49.3/50.2/51.0/51.9, t2:83.3/84.1/84.9/86.6/88.3/91.7/92.5/94.2

## Reading

The optimised value is a property of exact orbits. In a real campaign the chosen passes still carry orbit, attitude and distortion error, so treat the gap to the random median as the scheduling headroom, not as a guaranteed accuracy.
