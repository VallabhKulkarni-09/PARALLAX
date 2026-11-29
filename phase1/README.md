# Phase 1 — Observability of LEO-to-LEO timing vs. pointing bias

This directory is the **measurement-level** prototype. It does not render
images, detect stars, or plate-solve. It asks one question, and tries to
falsify it:

> Can a constant timing bias and a constant pointing bias be separated from
> line-of-sight measurements alone — and if so, under what geometry?

The answer is computed from the Fisher information matrix, not asserted.

An outward-facing summary of the result is in `../external_note.md`.

---

## What is modelled

Each observation is a unit line-of-sight vector from the observer to the target,
built from a real forward model:

1. **Light-time**: the target is evaluated at emission epoch `t - tau`, with
   `tau = |r_target(t - tau) - r_observer(t)| / c` solved iteratively.
2. **Aberration**: Lorentz aberration using the observer's velocity relative to
   GCRS (validated against `erfa.ab`).
3. **Pointing bias**: a constant offset in the local east/north tangent frame.
4. **Timing bias**: `true time = recorded time + dt`.

The state vector is `x = (dt, da, dd)` — one clock term, two pointing angles.

---

## The three numbers, and why only one is trustworthy on its own

| quantity | meaning | caveat |
|---|---|---|
| `rank` | numerical rank of the Fisher matrix | clean binary statement: rank < 3 means not separable |
| `kappa_scaled` | condition number after scaling parameters to (1 ms, 0.2″, 0.2″) | invariant *given* the scale vector |
| `max_corr` | max abs correlation between `dt` and a pointing component | **fully scale-invariant — the headline** |

For reading `max_corr`: 1.0 is perfectly degenerate, >0.9 is effectively
degenerate, ~0.3 is substantial separation (usable for a calibration design),
and <0.1 is comfortable. The threshold is a design judgement, not a theorem;
what matters is the ranking across geometries and the drop from the degenerate
case.

**Important:** the raw condition number of a Fisher matrix is **not**
unit-invariant. Mixing seconds and radians makes κ depend on the choice of
units, so a bare "κ ≈ 10⁶" is meaningless without stating the scaling. That is
why `max_corr` is reported as the primary metric and `kappa_raw` only for
continuity with the HLD. This is a genuine refinement over the HLD's framing,
not a cosmetic one.

---

## What is real vs. synthetic

| element | Phase 1 | note |
|---|---|---|
| Observer orbit | synthetic circular, 814 km / 98.65°; real Sentinel-3A `.EOF` for the gate | synthetic stand-in for most sweeps; the Sentinel-3A gate uses 6 days of real precise orbits via `Sp3Ephemeris`. A 30-day CryoSat-2 SP3 proxy run is also done |
| Target orbits | synthetic circular, varied i / altitude / RAAN | deliberate: the sweep needs independent control |
| Star field | **not used** | irrelevant at measurement level; needed only for the plate-solver |
| Images | **not used** | Phase 2, and only if the centroid metric must be defended |
| Centroid noise | 0.20″ per axis (swept) | **assumption** |
| Injected own-position error | 0–10 m, swept | **injected assumption**, not a measured value |
| Aberration frame | geocentric (GCRS) | barycentric/annual component is common-mode with stars; applied at plate-solve stage |

---

## Explicit assumptions (cite these in any writeup)

1. **Pointing bias is constant in the local tangent frame over an arc.** A bias
   fixed in inertial space was expected to be easier to separate, but on
   Sentinel-3A it is similar (3-pass median 0.21–0.28 vs 0.17–0.20), and a
   mounting error on a target-tracking camera is much harder (0.60–0.64). This
   is therefore not the conservative choice; see
   `results/pointing_models/`.
2. **Centroid noise is isotropic and Gaussian**, σ = 0.20″ per axis by default.
3. **Orbits are known exactly** in the synthetic sweep. Real SP3/EOF error
   enters only in the real-observer check, and is not propagated into the CRLB.
4. **Aberration is applied in GCRS** with the observer's geocentric velocity.
5. **Own-position error is an injected assumption**, not a measured value —
   same status as the centroid-noise assumption. It is a vector: the timing /
   pointing split depends on offset direction, so results are quoted as a
   range with an explicit worst case over directions, not a single ray.
6. **Pass selection is part of the model, not a neutral detail — and it is a
   first-order variable.** The first N passes of a repeating orbit are clustered
   at nearly the same relative phase, so the timing signature barely changes
   across them. Spreading the passes over the window samples many relative
   phases and changes the multi-pass result by a factor of a few. The synthetic
   report shows both samplings side by side, and the real-observer driver
   spreads by default (`--first-passes` restores the clustered sample). The
   earlier "inclination diversity" result was a by-product of the clustered
   default; see Finding 1. A single spread selection is still only one draw:
   `pass_selection_study.py` reports the distribution over random pass choices,
   and on real Sentinel-3A the 3-pass median is ~0.18 with p10 ~0.08 and p90
   ~0.42, so a single favourable value must not be quoted as typical.

---

## Running

```bash
# from phase1/
../.venv/bin/python -m pytest tests -q      # 50 tests
../.venv/bin/python run_phase1.py           # sweep + controls + noise + recovery
../.venv/bin/python tools/observer_node_study.py   # observer-node interaction control
../.venv/bin/python tools/pass_selection_study.py  # random-pass distribution (40 draws)
../.venv/bin/python tools/window_vs_spread_study.py  # campaign window vs sample span
```

Outputs land in `results/`:

- `phase1_sweep.csv` — machine-readable table
- `phase1_report.md` — the same table, formatted, with the pass-sampling control
- `phase1_figures.png` — inclination / RAAN / pass-sampling / noise panels
- `observer_node_study.md` — observer-node ensemble
- `pass_selection_study.md` — random-pass distribution
- `window_vs_spread_study.md` — campaign window vs sample span
- `real_observer_cryosat2.md` — real-LEO observer proxy
- `real_observer_s3a.md` — Sentinel-3A gate (real observer, 6-day campaign)
- `pass_selection_study_s3a.md` — random-pass distribution on real Sentinel-3A
- `window_vs_spread_study_s3a.md` — campaign window vs sample span, real Sentinel-3A

### Real observer (SP3 or Sentinel-3 EOF)

```bash
# validate one file (format is auto-detected)
../.venv/bin/python tools/check_sp3.py FILE.EOF --sat S3A

# run the sweep with a real observer; pass a directory or a glob
../.venv/bin/python tools/run_real_observer.py --sat S3A /path/to/S3A_OPER_AUX_POEORB_*.EOF

# add --controlled for the same-altitude inclination study; passes are spread
# across the window by default (use --first-passes for the old behavior)
../.venv/bin/python tools/run_real_observer.py --sat S3A --controlled /path/to/*.EOF

# add --pass-sampling to compare clustered first-N with spread passes
../.venv/bin/python tools/run_real_observer.py --sat S3A --pass-sampling /path/to/*.EOF

# distribution over random pass choices for the same real observer
../.venv/bin/python tools/pass_selection_study.py --observer /path/to/ \
    --sat S3A --draws 40 --passes 3 8 \
    --out results/pass_selection_study_s3a.md
```

Copernicus Data Space distributes Sentinel-3 precise orbits as `.EOF`, **not**
SP3, so the reader handles both. A free CDSE account is enough. To obtain the
files: create an account at `dataspace.copernicus.eu`, search the catalogue for
`S3A_OPER_AUX_POEORB` over the campaign dates, and download the `.EOF` products
(each covers about one day). No CDDIS/Earthdata account is needed for this path.
The multi-pass scenarios need at least a few days of files; one day gives only
the short-arc cases. The target orbits remain synthetic in this run — it is the
"does the synthetic sweep fool itself?" check on the observer/geometry side, not
a fully real target set.

SP3 files may be gzipped (ESA distributes them as `*.sp3.gz`); the loader
decompresses transparently. A real LEO can be obtained anonymously from ESA's
Navigation Support Office, which serves CryoSat-2 and Swarm SP3 without a login:

```bash
curl -O https://navigation-office.esa.int/products/cryosat2/261029.cs2.v4.sp3.gz
../.venv/bin/python tools/check_sp3.py 261029.cs2.v4.sp3.gz --sat L12
```

CryoSat-2 (`L12`, ~717 km, 92.0°) is a real-dynamics proxy, **not** Sentinel-3A.
Its results are in `results/real_observer_cryosat2.md`. The Sentinel-3A gate
itself has now run on 6 days of `.EOF` products and is written up in
`results/real_observer_s3a.md`; it reproduces the single-pass degeneracy and the
inclination falsification, and it shows the spread value is draw-dependent.

---

## Findings (what the sweep actually shows)

Run on 2026-01-01, synthetic circular orbits, observer at 814 km / 98.65°,
centroid σ = 0.20″. **Pass sampling turns out to be a first-order variable**, so
every scenario is shown under both samplings: the *first N* passes (the original
Phase 1 default) and passes *spread* across the 30-day window.

| scenario | first N | spread |
|---|---|---|
| 1 target, 1 pass, 2 s arc | **1.0000** | 1.0000 |
| 1 target, 1 pass, 60 s arc | 0.9960 | 0.9960 |
| 1 target, 1 pass, 300 s arc | 0.9324 | 0.9324 |
| 1 target, 3 passes, 60 s | 0.9530 | 0.9547 |
| 3 targets, 3 passes, mixed incl. | 0.3033 | 0.4843 |
| 3 targets, 3 passes, all polar | **0.9991** | **0.2424** |
| 5 targets, 5 passes, mixed incl. | 0.0245 | 0.1033 |

The single-pass rows are unaffected by pass sampling; the multi-pass rows are
not, and that is the point.

**Finding 1 — pass selection is as important as target geometry.** The first N
passes of a repeating orbit are clustered at nearly the same relative phase, so
the timing signature barely changes from pass to pass. That is why the original
all-polar set looked degenerate (0.9991). When passes are spread across the
window instead, the same set separates to 0.2424 — *better* than the mixed set
(0.4843). The "all-polar is the worst choice" result was an artifact of the
pass-selection convention, not a property of the orbit set. This is the most
important correction to the earlier Phase 1 write-up.

A single "spread" choice is still one sample, so I also drew N passes at random
from all available passes and repeated the draw 40 times
(`tools/pass_selection_study.py`, `results/pass_selection_study.md`):

| target inclinations | N = 3 median (p10–p90) | N = 8 median (p10–p90) |
|---|---|---|
| all 98.6 | 0.244 (0.082–0.572) | 0.180 (0.053–0.465) |
| 98.6 / 85 / 70 | 0.217 (0.116–0.374) | 0.109 (0.051–0.281) |
| 98.6 / 70 / 50 | 0.197 (0.071–0.365) | 0.114 (0.053–0.251) |
| 98.6 / 60 / 20 | 0.247 (0.106–0.392) | 0.107 (0.043–0.229) |

At three passes the four sets are statistically indistinguishable. At eight
passes the diverse sets are modestly better (median ~0.11 vs 0.18), but the
ranges still overlap. Nothing resembles the first-N gap. Inclination diversity
may give a weak improvement at high pass counts; it is not the first-order
driver.

**Span vs spread.** A follow-up control (`tools/window_vs_spread_study.py`,
`results/window_vs_spread_study.md`) holds target count and pass count fixed
and varies the campaign window from 1 to 30 days:

| campaign window | all-polar, clustered | all-polar, spread | diverse, clustered | diverse, spread |
|---|---|---|---|---|
| 1 d | 0.998 | 0.954 | 0.384 | 0.050 |
| 7 d | 0.998 | 0.868 | 0.384 | 0.248 |
| 30 d | 0.998 | 0.273 | 0.384 | 0.326 |

Keeping the same clustered passes, a longer campaign window does nothing: their
sample span stays at ~0.07 d and `max_corr` is flat. So the observations must
actually be separated in time. But the sample baseline is not a clean driver
either: the polar set improves as the sample span grows, while the diverse set
moves the other way within its selection noise. Neither the campaign window, nor
"spread" as such, nor a simple baseline scalar is a universal driver. For this
sky-fixed model the relevant quantity is now explicit. Let `g_i` be each
observation's two-component timing Jacobian column. Eliminating the two constant
pointing columns gives `sigma_dt^-2 = N * trace(Cov(g)) / sigma^2` and
`rho_k^2 = gbar_k^2 / (trace(Cov(g)) + gbar_k^2)`. A pointing offset absorbs
the mean timing signature `gbar`; only variation in apparent sky motion breaks
the degeneracy. This is implemented in `leo_obs.separability` and is checked
against the full Fisher calculation.

**Finding 2 — the HLD's velocity mechanism is wrong, and the replacement
variable is not inclination.** The HLD says a timing bias "scales with each
target's specific relative velocity while a true pointing bias does not." The
controlled inclination study holds relative speed essentially constant
(10.1–10.5 km/s) and varies only inclination:

| inclinations (deg) | v_rel (km/s) | first N | spread |
|---|---|---|---|
| all 98.6 | 10.40 | 0.998 | 0.273 |
| 98.6 / 85 / 70 | 10.42 | 0.391 | 0.258 |
| 98.6 / 70 / 50 | 10.49 | 0.384 | 0.326 |
| 98.6 / 60 / 20 | 10.10 | 0.146 | 0.111 |

So the separability does **not** come from the magnitude of the relative
velocity. But it does not come cleanly from inclination either: with spread
passes all four sets sit at 0.11–0.33 with no ordering. A RAAN-only control at
fixed polar inclination shows the same thing — node spacing at fixed inclination
does nothing under first-N sampling:

| case (3 targets, fixed altitude) | v_rel (km/s) | max corr (first N) |
|---|---|---|
| inc 98.6, RAAN 40/40/40 | 5.11 | 0.9977 |
| inc 98.6, RAAN 40/70/100 | 8.36 | 0.9983 |
| inc 98.6, RAAN 40/130/220 | 10.87 | 0.9975 |
| inc 50.0, RAAN 40/130/220 | 11.86 | 0.9573 |

The honest reading is that what matters is the **diversity of relative
observer–target geometry across the observation set** — the spread of the
local-frame timing direction. Pass phase supplies that diversity most directly;
inclination, node, and altitude offset can each contribute, but none of them is
identified as *the* driver by these data. The leading physical picture is that a
timing bias shifts each measurement along the projected relative-velocity
direction, so separation needs those directions to span the tangent plane; a
clustered set fails that regardless of how the targets are inclined.

**What survives, and what does not.** The robust claim is that multi-pass,
multi-target geometry separates timing from pointing: a single 2 s arc is
degenerate, a single 300 s arc is still ~0.93, and multi-pass datasets reach
roughly 0.1–0.2 at the median, with a wide spread over which passes are chosen.
The claim that **inclination diversity is the operative variable is withdrawn**:
it was confounded with first-N pass clustering, and under random pass selection
the sets overlap. Do not cite "span inclinations" as a design rule.

A real-observer proxy (CryoSat-2, below) agrees with the spread-sampled
synthetic result: all-polar 0.367, diverse 0.316 / 0.345 / 0.331 — no advantage.
The Sentinel-3A gate (`results/real_observer_s3a.md`) reaches the same
conclusion on the real target inclination: under spread sampling the four
controlled sets sit at 0.097–0.118 with no ordering, and the 40-draw random-pass
distribution has 3-pass medians of 0.168–0.197 (p10 ≈ 0.08, p90 ≈ 0.42) for all
four sets. The single 0.031 spread value is a favourable draw, not a typical
one.

The observer-node interaction is a real second-order effect on the absolute
value, but it does not create a robust ranking. Rotating the observer's node
under first-N sampling moves `max_corr` substantially:

| target set (all targets 800 km) | node 0° | 30° | 60° | 90° | 120° | 150° | median |
|---|---|---|---|---|---|---|---|
| all 98.6° | 0.9993 | 0.9987 | 0.9944 | 0.7517 | 0.9867 | 0.7623 | **0.9906** |
| 98.6 / 85 / 70 | 0.3905 | 0.3576 | 0.4001 | 0.2921 | 0.1454 | 0.4161 | **0.3740** |
| 98.6 / 70 / 50 | 0.3841 | 0.4724 | 0.2660 | 0.1147 | 0.3701 | 0.2714 | **0.3207** |
| 98.6 / 60 / 20 | 0.1464 | 0.2895 | 0.0587 | 0.1106 | 0.1839 | 0.1524 | **0.1494** |
| mixed 49.8/70/98.6 | 0.4039 | 0.2757 | 0.4628 | 0.0420 | 0.3005 | 0.3230 | **0.3118** |

The apparent ordering in this table is again first-N sampling. Under spread
sampling the same sets give 0.27 / 0.26 / 0.33 / 0.11 in the synthetic model
with no ordering, and 0.37 / 0.32 / 0.35 / 0.33 with the real observer. The
observer-node ensemble is a useful check on the absolute value; it does not
identify a robust ranking.

The single negative result to carry forward is therefore broader than "the
inclination effect did not replicate": **no single orbital element has been
shown to control separability.** The controlling quantity is the spread of
relative-geometry / timing directions, and it is set by the whole observation
schedule.

**Finding 3 — arc length matters independently of target count.** A single 2 s
arc is degenerate (corr ≈ 1). A single 300 s arc reduces the degeneracy to
corr 0.93 — still effectively degenerate, so one long arc is not sufficient by
itself, but the binary "single pass cannot separate" is too strong. Report the
claim at this precision rather than as a binary.

**Finding 4 — the estimator is efficient and consistent with the CRLB.**
Injecting 8 ms timing and 0.7″ / −0.4″ pointing recovers 7.9987 ms and
0.6948″ / −0.3995″, with errors well inside the formal 1σ bounds. The forward
model, Jacobian, and noise weighting are therefore self-consistent.

**Finding 5 — own-position error is detectable as excess residual, but its
timing/pointing split is direction-dependent.** A constant observer offset
along (1,1,1) injected into the truth only:

| offset (m) | dt bias (ms) | pointing bias (arcsec) | residual RMS (arcsec) |
|---|---|---|---|
| 0 | 0.0000 | 0.0000 | 0.0000 |
| 1 | −0.0194 | 0.0714 | 0.0608 |
| 5 | −0.0967 | 0.3570 | 0.3042 |
| 10 | −0.1934 | 0.7141 | 0.6084 |

This is a *deterministic* sensitivity test, not a noise-averaged one: no
centroid noise is added, so the exact 5×/10× scaling is a linearity check, not
an estimate of the typical response.

That single direction is one ray through a 3-D sensitivity. Sweeping the
direction at fixed 5 m magnitude:

| direction | dt bias (ms) | pointing bias (arcsec) | residual RMS (arcsec) |
|---|---|---|---|
| +x | −0.1050 | 0.0729 | 0.3331 |
| −x | 0.1050 | 0.0729 | 0.3331 |
| +y | −0.0624 | 0.1508 | 0.2917 |
| −y | 0.0624 | 0.1508 | 0.2917 |
| +z | −0.0005 | 0.5516 | 0.1180 |
| −z | 0.0005 | 0.5516 | 0.1180 |
| (1,1,1) | −0.0967 | 0.3570 | 0.3042 |
| (1,−1,1) | −0.0249 | 0.2073 | 0.2439 |

The split is strongly direction-dependent. A z-offset is absorbed almost
entirely as pointing (largest pointing bias, 0.55″, but the *smallest* residual,
0.12″); an x-offset moves the clock term most (0.105 ms) and leaves the largest
residual (0.33″). The 3×3 offset-to-bias map gives the bound over all unit
directions at 5 m: timing ≤ 0.122 ms, pointing ≤ 0.572″. So the honest statement
is a range, not the single (1,1,1) row.

The post-fit residual exceeding the 0.20″ centroid noise is a *detectability*
result, not a diagnosis: it flags that *something* is unmodelled, and a
mis-specified distortion term or noise model would inflate it too. Separating
own-position error from those alternatives needs more than this test.

**Real-file status.** The reader and GCRS path were validated three ways.
First, on a genuine IGS SP3 (`igv24200_00.sp3`: 53 satellites, 192 epochs, **no
velocity records** → spline fallback; recovered GCRS speed 3.878 km/s, correct
for GNSS). Second, a synthetic 800 km LEO orbit is written to SP3, parsed, and
read back through `Sp3Ephemeris`; the round trip recovers the orbit to metre
level and the LEO speed to cm/s, and a position-only variant exercises the
spline fallback. Third, the same LEO orbit is written as a Sentinel-3 EOF
(UTC timestamps, XML units), parsed, and read back; `tools/check_sp3.py`
reports 7.445 km/s and the correct 7192 km radius. Gzipped SP3 files (`*.sp3.gz`)
are also accepted. A real Sentinel-3A campaign needs a free Copernicus Data
Space account; the ingestion path for the `.EOF` files that CDSE actually
serves is implemented, and the gate has now been run on 6 days of files.

**Real-LEO proxy check — CryoSat-2.** To exercise the real observer path before
the CDSE files were available, I used 30 days of CryoSat-2 precise SP3 from ESA's
Navigation Support Office (anonymous, `L12`, 43,221 epochs at 60 s, 7.498 km/s).
CryoSat-2 is a real LEO, but its 92.0° inclination and ~717 km altitude differ
from Sentinel-3A's 98.65° / 814 km, so this is a real-dynamics proxy, not the
gate. Full tables are in `results/real_observer_cryosat2.md`.

With passes **spread** across the 30-day window (the driver's default), the
controlled inclination study holds target altitude at 800 km and target RAANs at
40/100/160, varying only inclination:

| target inclinations | real observer (spread) | synthetic observer, spread | synthetic observer, first N |
|---|---|---|---|
| all 98.6° | 0.3670 | 0.2734 | 0.9980 |
| 98.6 / 85 / 70° | 0.3157 | 0.2575 | 0.3905 |
| 98.6 / 70 / 50° | 0.3451 | 0.3264 | 0.3841 |
| 98.6 / 60 / 20° | 0.3306 | 0.1113 | 0.1464 |

This is the cleanest comparison in the project, and it says the inclination
effect is gone. Under spread sampling the real observer sits flat at 0.32–0.37
across all four sets, and the synthetic observer sits at 0.11–0.33 with no
ordering. Only the first-N synthetic column shows a gap, and that is the
pass-selection artifact identified in Finding 1.

The same conclusion holds for the default scenario table: with spread passes the
real observer gives mixed 0.4813 and all-polar 0.4522 (first-N: 0.5469 and
0.5739). Neither sampling shows the polar set behaving differently from the
mixed set.

**Sentinel-3A gate — real observer, 6-day campaign.** The CDSE `.EOF` products
have now been run (6 files, 52,561 epochs, 6.08 d, i ≈ 98.65°, ~800 km). Full
tables are in `results/real_observer_s3a.md`. The controlled inclination study,
with targets at 800 km and RAANs 40/100/160:

| target inclinations | obs | max_corr, first N | max_corr, spread |
|---|---|---|---|
| all 98.6° | 180 | 0.3375 | 0.0968 |
| 98.6 / 85 / 70° | 180 | 0.0541 | 0.1181 |
| 98.6 / 70 / 50° | 180 | 0.1413 | 0.1087 |
| 98.6 / 60 / 20° | 180 | 0.2328 | 0.1007 |

Again there is no inclination ordering. Single passes are degenerate
(2 s: 1.0000; 60 s: 0.9996; 300 s: 0.9888), and multi-pass scenarios separate
(mixed 3×3: 0.0311; polar 3×3: 0.1980; 5×5: 0.0947).

The spread values must be read against the random-pass distribution, because one
selection is one draw. On this observer, 40 draws of 3 passes per target give
medians 0.168–0.197 (p10 ≈ 0.08, p90 ≈ 0.42); 8 passes give medians 0.108–0.116
(p10 ≈ 0.05, p90 ≈ 0.24). The 0.0311 mixed value is below the 10th percentile —
a favourable draw, not a typical one. See `results/pass_selection_study_s3a.md`.

The pre-note span control also holds on the real observer: with target and pass
counts fixed, clustered passes stay flat at every campaign window from 1 to 6
days (0.338 polar, 0.141 diverse), so **a longer campaign alone does nothing**;
the spread rows are non-monotonic and do not track sample span cleanly. See
`results/window_vs_spread_study_s3a.md`.

**Consequence:** the inclination story does not survive a real observer *or*
spread pass sampling, and it does not survive the Sentinel-3A gate. The
controlling quantity is the spread of relative observer–target geometry / timing
directions across the observation schedule, not any single orbital element. This
should not be presented externally as a campaign design rule.

**Caveat that must accompany any of these numbers:** the CRLB is *formal*. It
assumes the stated centroid noise, perfect target orbits, and no unmodelled
systematics. The ~11 µs timing precision is not a claim that a real system will
achieve 11 µs; in a real deployment, orbit error, frame/attitude residuals, and
unmodelled distortions will dominate long before the photon-noise floor. The
honest use of these numbers is as a *ranking* and *geometry-design* tool, not as
an absolute performance promise.

---

## Not in Phase 1

- Full image-level pipeline (render, detect, centroid, plate-solve).
- A real target set. The Sentinel-3A `.EOF` observer gate has run (real
  observer, synthetic targets) and reproduces the single-pass degeneracy and the
  inclination falsification. Real target ephemerides (Starlette / AJISAI SP3)
  and a pass schedule are still needed for a fully real LEO-to-LEO measurement;
  the random-pass study shows pass selection changes the result materially, so a
  campaign would need a scheduling design, not just more targets.
- Patch-level streak centroiding (Phase 2, gated on whether that metric must be
  defended).
