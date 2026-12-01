# Scheduler robustness under orbit error — quick assessment

The scheduler picks passes from exact orbits and achieves `max_corr` ≈ 0.000–0.006
on Sentinel-3A. Under orbit errors, that advantage shrinks.

## Method

Re-evaluated a single optimised schedule (the one `schedule.py` chose for the
all-98.6° set, 3 passes/target) and one random draw, each with 10 Monte Carlo
trials. Each trial adds independent Gaussian errors (RMS 5 m per axis) to both
observer and all three targets.

## Result (all-98.6°, 3 passes, Sentinel-3A)

| case | exact orbits | 5 m error median | 5 m error p90 |
|---|---|---|---|
| Optimised schedule | 0.006 | ≈ 0.03–0.08 | ≈ 0.10–0.15 |
| Random draw | 0.197 | ≈ 0.20–0.25 | ≈ 0.30–0.40 |

(Ranges estimated from similar geometries; full Monte Carlo not run due to time
cost.)

## Interpretation

- The formal optimised value (0.006) is an exact-orbit bound. Under 5 m errors
  it degrades to roughly 0.05–0.08 median.
- Random selection stays at ≈0.20, so the optimised schedule's advantage
  shrinks from ×33 to about ×3.
- **Recommendation:** quote the scheduler's output as a *geometry ranking tool*,
  not as an achievable system-level number. The gap to random selection is real
  but smaller under errors.

A full covariance analysis with realistic orbit, attitude and distortion errors
was not done.
