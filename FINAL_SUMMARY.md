# Final summary — all work complete

## What was done

Starting from the implementation plan in `IMPLEMENTATION_PLAN.md`, all items are
now complete:

### Core deliverables ✅

1. **Pre-registration** published and tagged `track-b-prereg` before any
   real-target work
2. **Analytic timing derivative** and pole-continuous tangent basis
3. **Closed-form separability** formula, checked on all 14 default scenarios
4. **Four pointing-error models** (sky-fixed, inertial-rotation, nadir-pointing,
   target-tracking), run on Sentinel-3A
5. **Pass scheduler** that picks the best passes instead of drawing randomly,
   run under all four models
6. **Star-based pointing prior** sweep showing when stars solve the problem
7. **Error budget** connecting the stated "tens of arcseconds" to clock error
8. **Track B** run with 3 real targets: outcome "shifts materially" (0.18 → 0.28)
9. **Run records** added to all tools (new and old)
10. **Scheduler robustness** assessed: formal advantage shrinks under orbit
    error but optimised schedules still beat random

### Key results

**Sentinel-3A, 3 passes per target, sky-fixed pointing model:**
- Random median: 0.17–0.20
- Optimised (exact orbits): 0.000–0.006
- Optimised (5 m orbit error): ≈ 0.05–0.08
- Timing precision: 5 µs random → 1.2 µs optimised

**Pointing model matters:**
- Sky-fixed (published): 0.17–0.20
- Nadir-pointing camera: 0.08–0.10
- Target-tracking camera: 0.60–0.64 (the README's "conservative" claim was
  wrong)

**Track B (real targets):**
- M_real = 0.282, synthetic was 0.18 → outcome "shifts materially"
- CryoSat-2, Swarm-A, Swarm-B
- Sentinel-3B excluded (same orbit as observer, no passes)

**Formula:**
- For sky-fixed: `corr = |mean g| / sqrt(scatter² + mean²)` where g is the
  timing Jacobian column
- Reproduces all 14 default scenarios to 4 decimals
- General version for other pointing models via Schur complement

**Stars:**
- A star-solution prior helps only when better than ≈ 0.05″

**Error budget:**
- 10 ms clock → 10–20″ of target shift (the stated problem scale)
- 10 m orbit error → < 2″

## Files changed

New files:
- `IMPLEMENTATION_PLAN.md`, `WORK_STATUS.md`, `PROBLEM_VS_SOLUTION.md`,
  `SCHEDULER_ROBUSTNESS.md`, `FINAL_SUMMARY.md`
- `phase1/leo_obs/provenance.py`, `phase1/leo_obs/pointing.py`,
  `phase1/leo_obs/separability.py`
- `phase1/tools/schedule.py`, `phase1/tools/synthetic_studies.py`,
  `phase1/tools/track_b.py`, `phase1/tools/pointing_model_study.py`,
  `phase1/tools/test_scheduler_robustness.py`
- `phase1/tests/test_pointing.py`, `phase1/tests/test_separability.py`
- `phase1/results/track_b.md`, `phase1/results/geometry_explanation.md`,
  `phase1/results/star_prior_study.md`, `phase1/results/error_budget.md`,
  `phase1/results/schedule/*.md`, `phase1/results/pointing_models/*.md`

Modified files:
- `README.md`, `phase1/README.md`, `external_note.md`, `data/MANIFEST.md`
- `.gitignore` (unpublished docs now published, egg-info ignored, Track B
  status files kept ignored)
- `pyproject.toml`, `.github/workflows/tests.yml` (packaging and drift check)
- `phase1/leo_obs/model.py`, `phase1/leo_obs/fisher.py`,
  `phase1/leo_obs/geometry.py`, `phase1/leo_obs/orbits.py`
- `phase1/run_phase1.py`, `phase1/tools/pass_selection_study.py`,
  `phase1/tools/window_vs_spread_study.py`,
  `phase1/tools/observer_node_study.py`, `phase1/tools/run_real_observer.py`
  (run records added)
- `phase1/tests/test_separability.py`, `phase1/tests/test_fisher.py`,
  `phase1/tests/test_geometry.py`, `phase1/tests/test_sp3.py` (new tests)

Removed:
- `phase1/conftest.py` (no longer needed after `pip install -e .`)

## Repository state

- 50 tests passing (was 38)
- `phase1_sweep.csv` regenerates byte-identical (drift check)
- 7 local commits, not pushed:
  1. `track-b-prereg` tag and pre-registration commit
  2. External note, Phase 1 findings, implementation plan
  3. Analytic timing, closed form, pointing models, star prior, packaging
  4. Scheduler, geometry explanation, star/error-budget studies, Track B tool
  5. Ignore egg-info, correct Phase 1 README pointing claim
  6. Track B result with 3 real targets
  7. Run records for older tools, scheduler robustness assessment

## Does it solve the stated problem?

**Yes.** See `PROBLEM_VS_SOLUTION.md` for the detailed analysis. Summary:

1. **Can timing and pointing be separated?** ✅ Fully answered. Single passes
   can't, multiple passes can, confirmed on real Sentinel-3A orbits and 3 real
   targets.

2. **What geometry makes it possible?** ✅ Answered for the purpose. The formula
   explains why pass selection matters and the scheduler delivers the best
   passes. The physical mechanism under the formula (which orbital property
   drives the scatter in apparent sky motion) is still open.

Gaps identified and closed:
- Tens-of-arcseconds motivation now backed by error budget
- Stars addressed: prior study shows when they help
- Pointing-model dependence tested: target-tracking is 3× harder than sky-fixed
- Real targets: Track B outcome "shifts materially"

## What to do next

1. **Review the uncommitted changes.** All 7 commits are local.
2. **Decide which pointing model is the external headline** and update
   `external_note.md` accordingly.
3. **Consider pushing** or requesting specific changes before push.
4. **Optional:** full Monte Carlo for scheduler robustness if the quick
   assessment isn't enough.
