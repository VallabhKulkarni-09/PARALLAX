# Separating timing bias from pointing bias in LEO-to-LEO optical astrometry

## Summary

At measurement level, a single pass of a LEO target cannot separate a timing
(timestamp) bias from a pointing bias: the two are effectively degenerate, and
this holds even for a 300 s arc. Multiple passes over multiple targets do
separate them, substantially, but **how much depends on which passes are
scheduled** — not on target inclination. The headline number is a distribution,
not a point: with three passes per target, the median timing/pointing
correlation is ≈ 0.18, with a 10th–90th percentile range of roughly 0.08–0.42.
With eight passes it falls to ≈ 0.11 (0.05–0.24).

This note reports a measurement-level synthetic study validated against real
Sentinel-3A precise orbits. It does not use images, star detection, or
plate-solving, and it does not claim a system-level timing accuracy.

## What was measured

The quantity is the correlation between the timing-bias and pointing-bias
parameters in the Fisher information matrix of a joint least-squares fit. A value
of 1 means the two are perfectly degenerate; below about 0.1 they are comfortably
separable; above about 0.9 they are effectively degenerate in practice.

The model is a real forward model: light-time, special-relativistic aberration in
GCRS, a pointing bias held constant in the local tangent frame, isotropic
Gaussian centroid noise (σ = 0.20″ per axis by default), and a Jacobian built by
finite differences with a 10 ms timing step. The observer is real; the targets
are synthetic circular orbits, varied deliberately so that geometry can be
controlled. The headline metric is the maximum absolute correlation
(`max_corr`); a scale-explicit alternative (`kappa_scaled`) is kept as a
secondary number. The raw Fisher condition number is not quoted as a headline
because it mixes seconds and radians and is therefore unit-dependent.

## The result

Real Sentinel-3A precise orbits (6 days, 52,561 epochs at 10 s, i ≈ 98.65°,
~800 km) were used as the observer. Targets are 800 km at three nodes, varying
only inclination.

**Single pass.** Timing and pointing are degenerate at every arc length tested:

| arc | max_corr |
|---|---|
| 2 s | 1.0000 |
| 60 s | 0.9996 |
| 300 s | 0.9888 |

**Multiple passes and targets.** The separation is real but must be read as a
distribution. Drawing three passes per target at random from all available
passes, 40 times, gives:

| target inclinations | median | p10 | p90 |
|---|---|---|---|
| all 98.6° | 0.197 | 0.086 | 0.437 |
| 98.6 / 85 / 70° | 0.183 | 0.097 | 0.416 |
| 98.6 / 70 / 50° | 0.168 | 0.081 | 0.413 |
| 98.6 / 60 / 20° | 0.181 | 0.085 | 0.411 |

At eight passes per target the medians fall to 0.108–0.116 (p10 ≈ 0.05,
p90 ≈ 0.24). More passes help modestly; they do not make the problem vanish.

This distribution is the point. One spread selection in the same campaign gave
`max_corr` = 0.031, which is below the 10th percentile. Quoting that single value
would have overstated the separation by roughly a factor of six. A single number
from a pass-selection sweep, without the distribution around it, is exactly what
produced two of the three false mechanism claims this study had to retract.

## What is robust

1. **Single-pass degeneracy.** Stable across every revision of the analysis and
   every observer tested, real or synthetic. A single arc cannot separate the two
   biases.
2. **Multi-pass, multi-target separation.** Substantial at the honest median
   (~0.18 at three passes, ~0.11 at eight), not only at the best draw.
3. **Pass selection dominates.** With target and pass counts held fixed,
   clustered passes are flat at every campaign window from 1 to 6 days (0.338
   for the polar set, 0.141 for the diverse set), so a longer campaign alone does
   nothing. Spread selections move by a factor of several but non-monotonically.
   Across configurations, `max_corr` correlates −0.23 with the within-sample time
   span and +0.21 with campaign length — both weak.

## What is not claimed

- **Inclination diversity does not help.** This was tested directly, not left
  unexamined. With target altitude and nodes fixed and only inclination varying,
  the four sets sit at 0.097–0.118 under spread sampling with no ordering, on
  both the synthetic observer and real Sentinel-3A. A RAAN-only control at fixed
  inclination likewise shows no benefit (max |corr| ≈ 0.998). The earlier
  "span inclinations" design rule is withdrawn.
- **No design rule is offered.** Neither "spread the passes," nor "span the
  inclinations," nor "observe for longer" is validated as a campaign rule. The
  pass-quality trade-off is real: longer baselines can select worse passes.
- **The mechanism is open.** The results say *that* the range of relative
  observer–target geometry and timing directions sampled controls separability,
  not *why* its effect varies with how fast that geometry evolves. Three
  successive candidate mechanisms (relative velocity, inclination diversity, and
  simple time baseline) failed their controls. The mechanism is therefore stated
  as a hypothesis boundary, not replaced with a new positive claim.

## Caveats

1. **The observer is real; the targets are synthetic.** This validates the
   observer and geometry side of the model. It is not a fully real LEO-to-LEO
   measurement, which would need real target ephemerides and a pass schedule.
2. **One 6-day window, one campaign start.** The random-pass distributions are
   wide. No single value should be quoted as typical of the mission.
3. **The CRLB is formal.** Orbit error, attitude error, and distortion are not
   included. The implied timing precision is not a promise that a real system
   will achieve it; in deployment, those systematics will dominate long before
   the photon-noise floor. The honest use of these numbers is as a ranking and
   geometry-design tool.
4. **Centroid noise is an assumption** (0.20″ per axis by default), as is the
   injected own-position error (0–10 m, swept). Both are labeled assumptions, not
   measured values.

## A methodological takeaway

The most transferable result here is not any single number. It is a failure mode:
**a value from a pass-selection sweep is not a finding until it is shown with the
distribution of values the sweep could have produced.**

That failure occurred twice in this project before the distributional framing
caught it. The original inclination-diversity claim came from one pass sampling
(the clustered first-N default) and vanished under random sampling. The 0.031
separation came from one favourable draw and sits below the 10th percentile of
the same campaign's distribution. In both cases the number was real, reproducible
from its own inputs, and misleading as a summary.

The rule that follows is general: when a result depends on a selection — passes,
targets, epochs, seeds — report the median and a percentile range, and state the
selection procedure. This applies to any future sweep-based claim, independent of
this particular calibration problem.

## Reproducibility

The full Phase 1 package, assumptions, and per-study tables are in `phase1/`.
The real-observer gate is in `phase1/results/real_observer_s3a.md`; the
pass-selection distribution in `phase1/results/pass_selection_study_s3a.md`; the
window-versus-spread control in
`phase1/results/window_vs_spread_study_s3a.md`; the real-LEO proxy in
`phase1/results/real_observer_cryosat2.md`. The test suite is 38 tests.
