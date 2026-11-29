# Implementation plan: deliver what PARALLAX states

## Goal

The README states one question with two halves:

> Using line-of-sight measurements alone, can a timing error and a pointing
> error be separated, **and what observing geometry makes that possible?**

It also motivates the work with a real-system gap: space-based tracking is off
by tens of arcseconds where ground telescopes reach 1–2″.

Status today:

| stated item | status |
|---|---|
| Can they be separated? | Answered, for synthetic targets and a sky-fixed pointing bias |
| What geometry makes it possible? | Reported as open |
| Holds for real targets | Not run (Track B) |
| Holds for a realistic pointing error | Not tested (bias is sky-fixed, not camera-fixed) |
| Holds when stars are in the image | Not addressed |
| Tens-of-arcseconds motivation | Not connected to the analysis |

This plan closes each row. Each workstream ends with an acceptance test, so
"done" is checkable.

---

## Key finding that reshapes the plan

The "open mechanism" has a closed form in the current model. Check run on
2026-11-29 against the default scenarios.

In `model.py` the pointing bias is constant in the per-observation east/north
frame, so the pointing columns of every Jacobian are `-I` (measured deviation
≤ 1.1e-10 in all 14 scenario runs). Let `g_i` be the timing column of
observation `i`, i.e. the target's apparent angular velocity on the sky in that
frame (rad/s). With equal noise per observation, eliminating the pointing
parameters gives:

```
rho_k^2 = gbar_k^2 / ( trace Cov(g) + gbar_k^2 )      k = east, north
max_corr = max_k |rho_k|
sigma_dt^-2 = (N / sigma^2) * trace Cov(g)
```

`gbar` is the mean of `g_i` and `Cov(g)` its scatter. This formula reproduces
`max_corr` from `analyse()` to 4 decimals in all 14 cases (7 scenarios × first-N
and spread sampling), e.g. 0.9991 → 0.9991 (polar, first-N) and 0.2424 → 0.2424
(polar, spread).

Plain reading: **timing separates from pointing to the extent that the targets'
apparent sky motion varies across the observation set, relative to its average.**
A constant sky bias cannot mimic a varying motion. Clustered passes give nearly
identical `g_i`, so the ratio stays near 1. Inclination, node and relative speed
matter only through how they change `g_i`, which is why each failed as a
standalone explanation.

This answers the second half of the question for the current model, and gives a
cheap objective for scheduling (WS3). It must be re-derived for the other
pointing models in WS2, where the pointing columns are no longer `-I`.

---

## Workstreams

Effort assumes one engineer. Order is by dependency, not size.

### WS0 Foundation (1–2 days)

1. **Publish the pre-registration.** Remove `track_b_preregistration.md`,
   `external_note.md` and `phase1/README.md` from `.gitignore` and commit them
   *before* any Track B number exists. Tag the commit `track-b-prereg`.
2. **Packaging.** Add `pyproject.toml` (package `leo_obs`, entry points for the
   tools). Remove `conftest.py` path setup once `pip install -e .` works.
3. **Provenance.** Every results file gets a header: git commit, input file
   SHA-256s (from `data/MANIFEST.md`), seed, parameters.
4. **Results drift check.** A CI job regenerates `phase1_sweep.csv` (synthetic,
   no data files needed) and fails if it differs from the committed copy beyond
   1e-4.

Acceptance: fresh clone → `pip install -e .` → tests and drift check pass in CI;
pre-registration commit is dated before any Track B output.

### WS1 Model correctness (2–3 days)

1. **Analytic timing column.** Compute `g_i` from the light-time-corrected
   relative velocity projected onto the tangent plane, including the aberration
   derivative. Keep the central difference as a test oracle; require agreement
   to 1e-6 relative.
2. **Pole discontinuity.** `tangent_basis` switches reference axis when the line
   of sight is within ~1e-9 of the GCRS pole, which changes what a "constant"
   bias means mid-arc. Replace with a basis defined by the pointing model
   (WS2) and add a test with a line of sight crossing the pole.
3. **Closed-form module.** Add `leo_obs/separability.py` implementing the
   formula above, plus a test asserting agreement with `analyse()` on every
   default scenario.

Acceptance: all existing tests pass; new tests cover the analytic Jacobian, the
pole crossing and the closed form.

### WS2 Realistic pointing error (4–6 days)

The stated problem is a camera aimed wrong. A mounting error is fixed to the
spacecraft body, and the body rotates relative to the sky.

1. **Pointing-model interface** with three implementations:
   - `SkyFixed`: current behaviour (constant east/north offset).
   - `InertialRotation`: small constant rotation of all lines of sight.
   - `BodyFixed`: constant rotation in the camera frame; camera frame from an
     attitude law. Start with LVLH (nadir-pointing) and target-tracking.
2. Thread the model through `predict`, `jacobian` and `build_observation`
   without changing the default results.
3. Re-run the headline studies (single-pass, 3- and 8-pass random draws on
   Sentinel-3A) under each model.
4. Generalise the closed form: with pointing columns `-R_i`, eliminate pointing
   with a weighted projection and verify numerically as in WS1.3.

Acceptance: a table of 3-pass median / p10 / p90 for each pointing model. The
README's "conservative choice" claim is either supported by this table or
replaced with what the table shows.

### WS3 Answer "what geometry" and build the scheduler (4–5 days)

1. **Explain existing results.** For every study in `results/`, add `|gbar|`,
   `sqrt(trace Cov(g))` and the predicted `max_corr`. Shows that the clustered
   vs spread gap, the inclination null result and the observer-node spread all
   follow from the same ratio.
2. **Greedy pass scheduler** `tools/schedule.py`:
   - input: observer orbit file(s), target set, pass count budget, window;
   - candidate passes from `find_passes`; precompute `g_i` per pass;
   - objective: minimise `max_corr` (or maximise timing information
     `N · trace Cov(g)`), selected greedily with swap refinement;
   - output: ranked schedule, predicted `max_corr`, `sigma_dt`, and its
     percentile within the random-draw distribution.
3. Validate the scheduler's predicted numbers with a full `analyse()` run on
   the chosen passes.

Acceptance: on the Sentinel-3A campaign at 3 passes per target, report the
optimised value next to the random median 0.18 and p10 0.08. README replaces
"mechanism is open" with the formula and the optimised result.

### WS4 Stars in the image (2–3 days)

If the camera sees stars, plate-solving constrains pointing directly. The
question becomes how good that constraint must be before timing calibration no
longer needs multi-pass geometry.

1. Add a Gaussian prior on the pointing parameters, `sigma_prior` (from star
   solution quality), to the Fisher matrix.
2. Sweep `sigma_prior` from 0.1″ to 60″ for single-pass and multi-pass cases.
3. Document which real error remains as "pointing" once stars are used
   (camera-to-attitude-sensor misalignment, frame-level attitude error) and map
   it to the WS2 models.

Acceptance: a plot of `sigma_dt` and `max_corr` against `sigma_prior`, and one
paragraph in the README stating when stars make the problem disappear and when
it remains.

### WS5 Track B: real targets (3–5 days plus data wait)

Run exactly as pre-registered in `track_b_preregistration.md`.

1. Generalise `load_orbit_series` to load several target satellites; add a
   coverage and gap checker that runs before any correlation is computed.
2. Acquire ephemerides for the candidate list in fixed order; record filenames
   and hashes in `data/MANIFEST.md`.
3. Run 40 draws × 3 passes with the pre-registered parameters (`dt = 30 s`,
   `r_max = 4000 km`, 0.20″). Apply the decision rule unchanged.
4. Report the outcome and the per-target breakdown; update README and
   `external_note.md` as the rule requires.
5. Separately (not part of the pre-registered result), run the WS3 scheduler on
   the real targets.

Acceptance: `results/track_b.md` with the rule outcome, committed after the
pre-registration tag.

### WS6 Connect to the motivating gap (3–4 days)

The README opens with tens of arcseconds of error. Show how much of that a
clock error can explain and what else contributes.

1. Error budget per observation: timing bias (ms) × apparent angular rate,
   ephemeris error (observer and target), attitude jitter, distortion.
2. Treat ephemeris and attitude errors as consider parameters so their effect
   on the fitted `dt` and pointing is visible, extending the existing
   own-position sensitivity to targets.
3. A table: for typical LEO-to-LEO geometry, arcseconds of error from 1, 10 and
   100 ms of clock error next to the other terms.

Acceptance: the README's opening claim is backed by a table, or rewritten to
what the table supports.

---

## Sequence

```
WS0 ──> WS1 ──> WS2 ──> WS3 ──> WS4
  │                        │
  └──> WS5 data request    └──> WS5 run (after WS2, so real targets
                                 use the chosen pointing model)
WS6 can start after WS1
```

WS5 data acquisition should start in week 1 because it depends on external
downloads. The WS5 run uses the pre-registered parameters regardless of what
WS2–WS4 find; WS2 results are reported alongside, not substituted.

Total: about 4–5 weeks of focused work.

## Risks

| risk | effect | mitigation |
|---|---|---|
| Body-fixed bias (WS2) is much less separable | Headline number changes | Report it; it is the realistic case. The scheduler still applies |
| Fewer than 2 real targets with full coverage | Track B cannot run | Stop and report, as the pre-registration requires |
| Scheduler overfits to exact orbits | Optimised value not achievable in practice | Re-evaluate chosen passes under ephemeris perturbation (WS6 consider parameters) |
| Stars solve pointing well enough (WS4) | Problem narrows to residual misalignment | State the narrower scope; it is still the real-system question |

## Definition of done

- README answers both halves of the stated question with numbers and the
  closed-form explanation.
- The answer is shown for at least the sky-fixed and body-fixed pointing
  models, with and without a star prior.
- Track B outcome is published against the pre-registered rule.
- Every number in `results/` is regenerable from a tagged commit and hashed
  inputs.

---

## Status (2026-11-29)

| item | status |
|---|---|
| WS0 pre-registration committed and tagged | done, tag `track-b-prereg` before any Track B code or data |
| WS0 packaging, drift check | done; `conftest.py` removed, tests pass via `pip install -e .` |
| WS0 run records | done for the new tools (`leo_obs/provenance.py`); older tools unchanged |
| WS1 analytic timing column, pole-safe basis, closed form | done; closed form checked on all 14 default runs |
| WS2 pointing models | done; results in `phase1/results/pointing_models/`. The sky-fixed model is not conservative: target-tracking camera median 0.60 |
| WS2 generalised closed form | done as a Schur complement (`general_separability`), tested against the Fisher bound |
| WS3 explanation and scheduler | done; `results/geometry_explanation.md`, `results/schedule/` |
| WS4 star prior | done; `results/star_prior_study.md` and `.png` |
| WS5 Track B | tool and coverage check done; **not run**, target ephemerides not acquired (see `data/MANIFEST.md`) |
| WS6 error budget | done; `results/error_budget.md` |

Open: run Track B; extend run records to the older tools; test the scheduler
under orbit perturbation before quoting its numbers as achievable.
