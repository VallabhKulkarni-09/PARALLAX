<!-- run record
tool: tools/schedule.py
commit: 3e85f4d2a489+dirty
generated_utc: 2026-11-29T11:39:51+00:00
observer: real S3A, 6 file(s), 6.08 d
window_days: 6.033
passes: [3, 8]
draws: 40
seeds: 0..39
sigma_arcsec: 0.2
objective: corr
pointing_model: sky-fixed
arc: 60 s, 20 obs
input: S3A_OPER_AUX_POEORB_POD__20261123T074830_V20261028T215942_20261029T235942_DGNS.EOF sha256=361f45ae67afaa6f3ed2617fe1597775edbe914e4e056a2749489e77fe30d795
input: S3A_OPER_AUX_POEORB_POD__20261124T074955_V20261029T215942_20261030T235942_DGNS.EOF sha256=d8613bfce1efe6beb9df5eb866c976ac67caac136b5073b7bf25379f2a19129f
input: S3A_OPER_AUX_POEORB_POD__20261125T075010_V20261030T215942_20261031T235942_DGNS.EOF sha256=239b572861535be82d8519e3829fffe452d96ba114ddf2b8c82728bedc8a514d
input: S3A_OPER_AUX_POEORB_POD__20261126T074926_V20261031T215942_20261101T235942_DGNS.EOF sha256=93e4a6888a4b35833f44250d0e6e73ed4c2dc7701405adf0490f833f0f948b3e
input: S3A_OPER_AUX_POEORB_POD__20261127T074925_V20261101T215942_20261102T235942_DGNS.EOF sha256=21efef52201bc085d885c2644c84222be3e87c47c686845fa837f329ae6ecbaa
input: S3A_OPER_AUX_POEORB_POD__20261128T074932_V20261102T215942_20261103T235942_DGNS.EOF sha256=28684c48ef11c01e74c778b34d54f48dac0badd23a9848bae6dbceef0b500827
-->

# Optimised versus random pass schedules

Observer: real S3A, 6 file(s), 6.08 d. Targets: 800 km, RAANs 40/100/160, inclination varies. Pointing model: `sky-fixed`. Objective: minimise `corr`.

Random columns use the same pass lists and seeds as `pass_selection_study.py`. `opt (sum)` is the scheduler's own score from summed per-pass Fisher matrices; `opt (Fisher)` re-checks it with the full analysis. `pct` is the percentage of random draws that are worse than the optimised schedule.

## N = 3 passes per target

| target inclinations | random median | p10 | p90 | opt (sum) | opt (Fisher) | pct | σ_dt random median (µs) | σ_dt opt (µs) |
|---|---|---|---|---|---|---|---|---|
| all 98.6 | 0.197 | 0.086 | 0.437 | 0.006 | 0.006 | 100 | 4.9 | 1.1 |
| 98.6 / 85 / 70 | 0.183 | 0.097 | 0.416 | 0.006 | 0.006 | 100 | 5.3 | 1.1 |
| 98.6 / 70 / 50 | 0.168 | 0.081 | 0.413 | 0.004 | 0.004 | 100 | 5.3 | 1.1 |
| 98.6 / 60 / 20 | 0.181 | 0.085 | 0.411 | 0.000 | 0.000 | 100 | 5.3 | 1.3 |

Chosen pass epochs (hours after window start, per target):

- all 98.6: t0:87.9/89.6/143.4, t1:5.5/109.8/143.4, t2:77.8/81.2/83.7
- 98.6 / 85 / 70: t0:87.9/89.6/128.3, t1:0.5/2.2/3.9, t2:58.0/59.6/61.3
- 98.6 / 70 / 50: t0:87.9/89.6/111.5, t1:69.5/71.2/72.9, t2:11.7/13.4/15.1
- 98.6 / 60 / 20: t0:82.9/89.6/128.3, t1:35.9/49.3/51.0, t2:1.7/3.4/20.2

## N = 8 passes per target

| target inclinations | random median | p10 | p90 | opt (sum) | opt (Fisher) | pct | σ_dt random median (µs) | σ_dt opt (µs) |
|---|---|---|---|---|---|---|---|---|
| all 98.6 | 0.110 | 0.046 | 0.258 | 0.000 | 0.000 | 100 | 2.3 | 1.2 |
| 98.6 / 85 / 70 | 0.115 | 0.050 | 0.239 | 0.000 | 0.000 | 100 | 2.5 | 1.2 |
| 98.6 / 70 / 50 | 0.108 | 0.050 | 0.239 | 0.000 | 0.000 | 100 | 2.5 | 1.2 |
| 98.6 / 60 / 20 | 0.116 | 0.050 | 0.236 | 0.000 | 0.000 | 100 | 2.5 | 1.2 |

Chosen pass epochs (hours after window start, per target):

- all 98.6: t0:0.4/1.3/2.1/3.0/77.8/89.6/108.1/124.9, t1:37.5/49.2/81.2/139.2/140.9/141.8/142.6/143.4, t2:77.0/77.8/79.5/80.4/81.2/82.0/82.9/83.7
- 98.6 / 85 / 70: t0:0.4/1.3/3.0/27.4/82.9/89.6/123.2/135.0, t1:0.5/12.3/25.7/61.9/62.7/101.4/110.7/112.4, t2:58.0/68.1/71.4/74.0/74.8/75.6/76.5/77.3
- 98.6 / 70 / 50: t0:1.3/3.0/3.8/24.0/84.6/89.6/116.5/136.7, t1:1.4/3.9/17.4/26.6/55.2/69.5/71.2/78.8, t2:13.4/15.1/31.9/67.3/68.1/73.1/76.5/79.0
- 98.6 / 60 / 20: t0:0.4/1.3/2.1/3.0/82.9/89.6/124.9/128.3, t1:3.1/3.9/9.8/44.3/47.7/48.5/50.2/51.0, t2:6.7/79.1/79.9/90.0/90.8/91.7/92.5/94.2

## Reading

The optimised value is a property of exact orbits. In a real campaign the chosen passes still carry orbit, attitude and distortion error, so treat the gap to the random median as the scheduling headroom, not as a guaranteed accuracy.
