# Results Summary

All results are in `phase1/results/`. Every file starts with a run record (git commit, input file hashes, parameters).

## Main Tables

### Synthetic sweep baseline
**File:** `phase1_sweep.csv`, `phase1_report.md`

| Scenario | max_corr (first N) | max_corr (spread) |
|---|---|---|
| 1 target, 1 pass, 2s | 1.0000 | 1.0000 |
| 1 target, 1 pass, 300s | 0.9324 | 0.9324 |
| 3 targets, 3 passes, mixed | 0.3033 | 0.4843 |
| 3 targets, 3 passes, polar | 0.9991 | 0.2424 |
| 5 targets, 5 passes, mixed | 0.0245 | 0.1033 |

**Key finding:** Clustered "first N" passes fail (polar: 0.9991); spread passes work (0.2424). This isn't about inclination—it's about sampling different target motion directions.

---

### Random pass distribution (Sentinel-3A, 40 draws)
**Files:** `pass_selection_study_s3a.md`, `pointing_models/pass_selection_*.md`

**Sky-fixed model, 3 passes:**
| Target set | Median | p10 | p90 | Min | Max |
|---|---|---|---|---|---|
| All polar | 0.197 | 0.086 | 0.437 | 0.047 | 0.618 |
| Mixed | 0.168–0.183 | 0.081–0.097 | 0.413–0.416 | 0.015–0.039 | 0.632–0.642 |

**Other pointing models** (all polar, 3 passes):
- Inertial rotation: 0.208 (0.080–0.447)
- Nadir-pointing camera: **0.080** (0.048–0.104) — easier than sky-fixed
- Target-tracking camera: **0.603** (0.367–0.704) — 3× harder

---

### Optimized schedules
**Files:** `schedule/schedule_s3a_*.md`

**Sky-fixed, 3 passes:**
| Target set | Random median | Optimized | σ_dt random → opt |
|---|---|---|---|
| All polar | 0.197 | 0.006 | 4.9 µs → 1.1 µs |
| Mixed | 0.168–0.183 | 0.000–0.006 | 5.3 µs → 1.1–1.3 µs |

Optimized beats **100% of random draws** under every pointing model.

---

### Track B: Real targets
**File:** `track_b.md`

**Setup:** Sentinel-3A observer, 3 real targets (CryoSat-2, Swarm-A, Swarm-B), 40 draws × 3 passes

**Result:** M_real = **0.282** (p10 0.046, p90 0.563)

**Outcome:** "shifts materially" (pre-registered rule). Synthetic baseline was 0.18; real targets gave 0.28. This is not an artefact (< 0.5), just ~50% higher than ideal circular orbits.

| Target | Altitude | Passes available | Single-target median |
|---|---|---|---|
| CryoSat-2 | 727 km | 31 | 0.407 |
| Swarm-A | 422 km | 22 | 0.638 |
| Swarm-B | 474 km | 39 | 0.419 |

---

### Geometry explanation
**File:** `geometry_explanation.md`

For sky-fixed, the closed form is:
```
corr = |mean g| / sqrt(scatter² + mean²)
```
where `g` is the timing Jacobian (target's apparent angular velocity on sky). Reproduces all 14 scenarios to 4 decimals.

| Scenario | |mean g| (″/s) | scatter (″/s) | Predicted | Actual |
|---|---|---|---|---|
| 1 pass, 2s | 1035 | 3 | 1.0000 | 1.0000 |
| 3×3 polar, first N | 1385 | 60 | 0.9991 | 0.9991 |
| 3×3 polar, spread | 344 | 1369 | 0.2424 | 0.2424 |

---

### Star prior study
**File:** `star_prior_study.md`

A star-solution prior helps only when better than ~0.05″. At typical plate-solve quality (0.1–0.2″), it barely changes the result:

| Prior σ | 1 pass, 300s | 3×3 spread |
|---|---|---|
| none | 0.932 | 0.484 |
| 0.1″ | 0.888 | 0.479 |
| 0.2″ | 0.921 | 0.483 |
| 0.005″ | 0.143 | 0.154 |

---

### Error budget
**File:** `error_budget.md`

**Scale check:** At 2,400 km median range, clock error moves the target:
- 1 ms → 1.0″
- 10 ms → 10.1″
- 100 ms → 100.5″

**Orbit error leakage (5 m offset):**
| Direction | dt bias (ms) | pointing bias (″) | residual RMS (″) |
|---|---|---|---|
| +x | 0.153 | 0.128 | 0.271 |
| +z | 0.038 | 0.448 | 0.138 |

The split is direction-dependent. Worst-case timing: 0.122 ms per 5 m; worst-case pointing: 0.572″ per 5 m.

---

## How to regenerate

All results are reproducible:

```bash
cd phase1

# Main sweep
python run_phase1.py

# Random distributions
python tools/pass_selection_study.py --observer ../campaign_data --sat S3A --draws 40

# Scheduler
python tools/schedule.py --observer ../campaign_data --sat S3A

# Synthetic studies
python tools/synthetic_studies.py

# Track B (needs real target data in campaign_data/track_b/)
python tools/track_b.py --observer ../campaign_data --sat S3A \
  --target cryosat-2=L12:../campaign_data/track_b/cryosat2 \
  --target swarm-a=L47:../campaign_data/track_b/swarm-a \
  --target swarm-b=L48:../campaign_data/track_b/swarm-b \
  --unavailable "sentinel-3b=same orbit, no passes"
```

The CI drift check fails if `phase1_sweep.csv` changes by more than 1e-4.
