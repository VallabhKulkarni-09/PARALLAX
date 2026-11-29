# Sentinel-3A gate: real observer ephemeris

**Status: the Sentinel-3A gate has run.** This uses real Sentinel-3A precise
orbits as the observer and synthetic target orbits, with the same forward model,
Fisher matrix and estimator as the rest of Phase 1. It is the "does the synthetic
sweep fool itself on a real observer?" check that the CryoSat-2 proxy
(`real_observer_cryosat2.md`) could not close, because CryoSat-2 is a different
inclination and altitude.

What this does **not** do: it does not use real target orbits. A fully real
LEO-to-LEO measurement still needs real target ephemerides and a pass schedule.
The mechanism behind the remaining spread is still open (see the end).

## Data

Six Copernicus Data Space precise-orbit products:

```
S3A_OPER_AUX_POEORB_POD__20261123T074830_V20261028T215942_20261029T235942_DGNS.EOF
... through ...
S3A_OPER_AUX_POEORB_POD__20261128T074932_V20261102T215942_20261103T235942_DGNS.EOF
```

- Format: Earth Explorer EOF (XML), Earth-fixed frame, UTC timestamps. Read by
  `leo_obs/eof.py`, which strips the `UTC=` prefix and does **not** apply the
  SP3 TAI+19 s conversion.
- 9,361 epochs per file at 10 s; 6 files concatenated and de-duplicated to
  **52,561 epochs over 6.08 d**, uniform 10 s spacing, no gaps.
- Consecutive files share 721 epochs; maximum position disagreement 0.5–3.0 mm
  and velocity disagreement below 0.01 mm/s, so the daily products are mutually
  consistent and the concatenation is clean.
- GCRS check: |r| ≈ 7,173–7,187 km, |v| ≈ 7.453 km/s.
- Osculating elements: altitude ≈ 795–808 km, i ≈ 98.65°, e ≈ 0.001, RAAN
  drifting ≈ 1.0°/day (sun-synchronous), period ≈ 101 min. This is consistent
  with Sentinel-3A, so the files are the expected products.

## Default scenarios (spread passes, 6-day window)

| scenario | obs | max_corr | CRLB dt (ms) |
|---|---|---|---|
| 1 target, 1 pass, 2 s arc | 10 | 1.0000 | 78.9 |
| 1 target, 1 pass, 60 s arc | 20 | 0.9996 | 1.96 |
| 1 target, 1 pass, 300 s arc | 40 | 0.9888 | 0.302 |
| 1 target, 3 passes, 60 s arc | 60 | 0.1167 | 0.033 |
| 3 targets, 3 passes, mixed incl. | 180 | 0.0311 | 0.0080 |
| 3 targets, 3 passes, all polar | 180 | 0.1980 | 0.0089 |
| 5 targets, 5 passes, mixed incl. | 500 | 0.0947 | 0.0055 |

**Single-pass timing and pointing are effectively degenerate on real Sentinel-3A.**
Even a 300 s arc stays at 0.99. Multi-pass, multi-target configurations separate
them, but the *specific* spread value is one pass selection — see below.

## Controlled inclination study (targets all 800 km, RAANs 40/100/160)

Only inclination varies; altitude and nodes are held fixed.

| target inclinations | obs | max_corr, first N | max_corr, spread |
|---|---|---|---|
| all 98.6° | 180 | 0.3375 | 0.0968 |
| 98.6 / 85 / 70° | 180 | 0.0541 | 0.1181 |
| 98.6 / 70 / 50° | 180 | 0.1413 | 0.1087 |
| 98.6 / 60 / 20° | 180 | 0.2328 | 0.1007 |

Under spread sampling the four sets sit in 0.097–0.118 with no ordering. Under
first-N sampling the ordering is scrambled and not monotonic in inclination
diversity. **Inclination diversity is not the operative variable on the real
observer either.** This agrees with the CryoSat-2 proxy and with the synthetic
random-pass study.

## Pass selection is still first-order

| scenario | first N | spread |
|---|---|---|
| mixed incl. (default) | 0.5203 | 0.0311 |
| all polar (default) | 0.4743 | 0.1980 |
| controlled all 98.6 | 0.3375 | 0.0968 |
| controlled 98.6 / 85 / 70 | 0.0541 | 0.1181 |
| controlled 98.6 / 70 / 50 | 0.1413 | 0.1087 |
| controlled 98.6 / 60 / 20 | 0.2328 | 0.1007 |

The spread column is not uniformly better than first-N: one controlled set
(98.6/85/70) is slightly worse spread than clustered. This is the same
configuration dependence documented for CryoSat-2, and it is why neither column
may be read as a design rule.

## How much does the choice of passes matter? (40 random draws)

A single spread selection is one sample. `results/pass_selection_study_s3a.md`
draws N passes per target at random from all passes in the window, 40 times, and
reports the distribution. Targets are 800 km at RAANs 40/100/160, anchored at the
campaign start; only inclination varies.

| target inclinations | N=3 median | p10 | p90 | N=8 median | p10 | p90 |
|---|---|---|---|---|---|---|
| all 98.6° | 0.197 | 0.086 | 0.437 | 0.110 | 0.046 | 0.258 |
| 98.6 / 85 / 70° | 0.183 | 0.097 | 0.416 | 0.115 | 0.050 | 0.239 |
| 98.6 / 70 / 50° | 0.168 | 0.081 | 0.413 | 0.108 | 0.050 | 0.239 |
| 98.6 / 60 / 20° | 0.181 | 0.085 | 0.411 | 0.116 | 0.050 | 0.236 |

Two things follow.

1. **The headline spread value must be quoted as a distribution, not a point.**
   The 0.0311 mixed default sits below the 10th percentile of the 3-pass draws;
   it is a favourable selection, not a typical one. A representative statement
   for this observer and window is: at 3 passes per target, median `max_corr`
   ≈ 0.17–0.20 (p10 ≈ 0.08, p90 ≈ 0.42); at 8 passes, median ≈ 0.11 (p10 ≈ 0.05,
   p90 ≈ 0.24). More passes help modestly; they do not make the problem vanish.
2. **Inclination remains irrelevant.** At both 3 and 8 passes the four
   inclination sets have medians within ~0.03 of each other and nearly identical
   ranges. The real observer reproduces the synthetic falsification.

## Campaign window alone does nothing (real observer)

The pre-note check: hold target count (3) and pass count (3 per target) fixed,
vary only the campaign window from 1 to 6 days, and compare clustered selection
(`first`/`last`) with `spread`. Full table in
`results/window_vs_spread_study_s3a.md`.

| campaign window (d) | all 98.6°: first | all 98.6°: spread | diverse: first | diverse: spread |
|---|---|---|---|---|
| 1 | 0.338 | 0.201 | 0.141 | 0.216 |
| 2 | 0.338 | 0.146 | 0.141 | 0.283 |
| 3 | 0.338 | 0.032 | 0.141 | 0.308 |
| 4 | 0.338 | 0.244 | 0.141 | 0.145 |
| 5 | 0.338 | 0.187 | 0.141 | 0.043 |
| 6 | 0.338 | 0.097 | 0.141 | 0.077 |

- The clustered (`first`) rows are **constant** at every window: 0.338 for the
  polar set and 0.141 for the diverse set, with a within-sample span fixed at
  ~0.07–0.08 d. **A longer campaign window alone does nothing.**
- The `spread` rows are non-monotonic in both sets. Their within-sample span
  grows with the window, but `max_corr` does not track it cleanly.
- Across all configurations, `max_corr` vs sample span is −0.23 and vs campaign
  window +0.21 — both weak.

So the pre-note control holds on the real observer: the campaign duration is not
the lever, and a simple baseline scalar is not a sufficient explanation. The
mechanism stays open.

## What the gate establishes

1. **The single-pass degeneracy is real and robust.** It holds on real
   Sentinel-3A dynamics, at every arc length tested, and does not depend on pass
   selection.
2. **Multi-pass, multi-target geometry does separate timing from pointing on a
   real observer.** The separation is substantial (median ~0.11–0.20), not the
   near-perfect separation a favourable single draw suggests.
3. **Inclination diversity is not the controlling variable.** Falsified on the
   synthetic sweep, on the CryoSat-2 proxy, and now on Sentinel-3A.
4. **Pass selection is first-order and configuration-dependent.** Any single
   spread or first-N value is one sample.

## Caveats

1. **Targets are synthetic.** Only the observer is real. This validates the
   observer/geometry side; it is not a real LEO-to-LEO measurement.
2. **One 6-day window, one campaign start.** The Sentinel-3A window is short and
   the random-pass distributions are wide. Do not quote any single value as
   typical of the mission.
3. **The mechanism is open.** The results say *that* the relative
   observer–target geometry/timing directions sampled control separability, not
   *why* their effect varies with how fast that geometry evolves. No positive
   mechanism is claimed.
4. **CRLB is formal.** Orbit error, attitude error and distortion are not
   included. The ~10 µs timing precision is not a system-level claim.
5. **Pass availability depends on target node and phase.** An 800 km target at
   RAAN 40 anchored at a fixed reference epoch had no pass under 4000 km in this
   6-day window, while the same target anchored at the campaign start did. The
   controlled study anchors targets at the campaign start so that passes exist.
   A real campaign would need a scheduling design, not an arbitrary node set.
