# PARALLAX

[![tests](https://github.com/VallabhKulkarni-09/PARALLAX/actions/workflows/tests.yml/badge.svg)](https://github.com/VallabhKulkarni-09/PARALLAX/actions/workflows/tests.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.12](https://img.shields.io/badge/python-3.12-blue.svg)](https://www.python.org/downloads/release/python-3120/)

Time-tag and pointing calibration for space-based optical trackers.

A LEO target crosses the sky at about 1″ per millisecond of clock error, so a 10 ms timestamp latency and a 10″ camera misalignment look the same on one arc. PARALLAX works out when the two can be separated, what it takes to measure the latency, and gives a pipeline that fits it from plate-solved frames.

## Answer

| question | answer | source |
|---|---|---|
| Can one pass separate clock from pointing? | No. Correlation is 1.000 for a 2 s arc and 0.932 for a 300 s arc | [`phase1_report.md`](phase1/results/phase1_report.md) |
| How should the sensor observe? | Sidereal tracking, fitting both streak endpoints. For LEO targets the median σ_latency is **27 µs**, against 699 µs for rate tracking | [`calibration_study.md`](phase1/results/calibration/calibration_study.md) |
| What pointing stability does rate tracking need? | **≤ 1″ pass to pass** for σ_latency ≤ 1 ms. With pointing free each pass it is 10.6 ms | same |
| What target orbits are good enough? | Laser-ranging or GNSS-POD grade. With errors independent per pass, TLE-class orbits give 1.96 ms against 27 µs | same |
| Do GPS satellites make good targets? | Only for rate-track sensors, where they keep 59% of frames plate-solved. They move slowly, so sidereal σ_latency is 189 µs against 27 µs for LEO | same |
| Does the fit recover a known latency end to end? | Yes, on simulated data: 12.536 ± 0.054 ms for an injected 12.500 ms (Graz telescope, LAGEOS-1, LARES, Starlette) | [`ground_validation.md`](phase1/results/calibration/ground_validation.md) |

The study numbers are medians over 40 random campaigns of 3 targets × 3 arcs × 20 frames, seen from the real Sentinel-3A orbit. Every other parameter is fitted alongside the latency. They are Cramér–Rao bounds for the stated model: use them to compare designs and set requirements, not as demonstrated accuracy. No real images have been processed yet.

## Model

[`leo_obs/calib.py`](phase1/leo_obs/calib.py)

```
t_true(s) = t_tag + latency + drift·(t_tag − t_ref) + s·(T + dT)
```

`s` is the position within the exposure (0 = shutter open, 1 = shutter close). `T` is the commanded exposure and `dT` the exposure-duration error. `latency` is the constant offset being calibrated.

| piece | model |
|---|---|
| tracking | **rate**: the camera follows the target, so the target is a point and stars trail. **sidereal**: the camera holds still on the stars, so the target streaks and both endpoints are measured |
| plate solve | a frame is solved if its star trail is ≤ 10″. Solved frames measure the target against their own stars, with a 0.1″ per-frame error shared by both endpoints. Unsolved frames use 5″ attitude knowledge plus a fitted misalignment |
| pointing | 3-axis misalignment in the camera frame, roll included: `constant`, `harmonic` (+ once per orbit) or `per-pass` (+ an offset per pass, with the stability as its prior) |
| target orbits | radial/along-track/cross-track offset per target or per pass, with a prior set by the product class ([`targets.py`](phase1/leo_obs/targets.py)) |
| visibility | target sunlit, ≥ 40° from the Sun, ≥ 5° above the Earth limb (space) or ≥ 20° elevation in darkness (ground), rate ≤ 1°/s, range limit ([`visibility.py`](phase1/leo_obs/visibility.py)) |
| noise | 0.2″ per endpoint centroid (0.5″ for the ground run). Shared plate or attitude error is modelled as correlated across both endpoints of a frame |

Each frame reduces to a 15-column Jacobian in fixed internal parameters. A campaign layout maps those columns onto the parameters actually being fitted, so one geometry build scores many configurations. Only the clock column uses finite differences; drift and exposure follow from it by the chain rule. Pointing and orbit columns are exact geometric derivatives.

### Orbit priors

These are order-of-magnitude assumptions. Replace them with the stated accuracy of the products you actually use.

| class | (R, T, N) 1σ, m |
|---|---|
| `slr-precise` | 0.01, 0.02, 0.02 |
| `gnss-igs` | 0.025, 0.025, 0.025 |
| `leo-pod` | 0.03, 0.05, 0.05 |
| `slr-cpf` (prediction) | 1, 10, 1 |
| `tle` | 100, 1000, 200 |

### Why the orbit model matters

Within one 60 s arc, a free orbit offset can absorb any constant shift in relative position, including most of the observer's own timing signature. If the error is independent per pass, only the curvature of each arc carries the latency. A constant offset per target can still be separated, because passes days apart see the target's RTN frame at different orientations. Precise products behave like the second case; TLEs and predictions behave like the first.

### Plate-solved RA/Dec are not the model LOS

A plate solve against Gaia removes the stars' aberration, which comes from the observer's full barycentric velocity. The model LOS for an Earth-orbiting target uses only the geocentric velocity. The difference is the ~20″ annual aberration, so [`astrometry.py`](phase1/leo_obs/astrometry.py) converts with `apparent = aberrate(astrometric, v_earth + v_obs)`. On the ground run, skipping that conversion leaves 11.8″ residuals and moves the latency by 1.8 ms.

## Verification

- **Noise-free injection** recovers every parameter to ~2×10⁻³ σ, with latency good to tens of ns. Below that, the finite-difference clock column sets the floor.
- **Monte Carlo** over 25 noisy fits gives a latency scatter of 858 µs against 955 µs predicted for rate tracking, and 24.8 µs against 26.8 µs for sidereal. χ²/dof is 1.0–1.1.
- **Jacobian** columns match central differences. The roll columns in rate mode differ only at second order, because the target sits on the boresight.
- **Interpolation**: dropping every other node and interpolating it back gives 1.6 cm error for IGS GPS orbits at a 30 min step, and 1.4 mm for LAGEOS CPF at 120 s.
- **Ground pipeline** over 7 seeds gives latency z-scores of +0.67, +0.03, −0.26, +0.32, −2.61, −0.84 and −0.90.
- **Phase 1** is unchanged: the 50 tests pass and the synthetic sweep regenerates byte-identical.

## Phase 1: the separability result

The original 3-parameter study fits one clock offset and one 2-angle pointing offset over 6 days, against perfect target orbits. For the sky-fixed pointing model, eliminating pointing gives a closed form ([`separability.py`](phase1/leo_obs/separability.py)):

```
corr_k   = mean(g_k) / sqrt(tr Cov(g) + mean(g_k)^2)
σ_dt^-2  = N · tr Cov(g) / σ^2
```

`g` is the target's apparent angular velocity. A constant pointing offset can reproduce only the **mean** of `g`, so timing information comes from its **scatter** across passes. That is the mechanism behind everything above.

| configuration (sky-fixed pointing) | max_corr | σ_dt |
|---|:---:|:---:|
| 1 pass, 2 s arc (synthetic) | 1.000 | 19.7 ms |
| 1 pass, 300 s arc (synthetic) | 0.932 | 100 µs |
| S3A, 3 targets × 3 passes, random | 0.18 (p10–p90 0.08–0.42) | 4.9–5.3 µs |
| S3A, 3 targets × 3 passes, scheduled | 0.000–0.006 | 1.1–1.3 µs |
| S3A, real CryoSat-2 / Swarm-A/B targets | 0.282 (0.05–0.56) | not computed |

Sources: [`phase1_report.md`](phase1/results/phase1_report.md), [`schedule_s3a_sky-fixed.md`](phase1/results/schedule/schedule_s3a_sky-fixed.md), [`track_b.md`](phase1/results/track_b.md).

The µs-level σ_dt values come from assumptions the calibration model drops: constant pointing, perfect orbits and no visibility mask. Treat them as the mechanism, not as a design number.

**Pointing model.** Median max_corr at 3 passes ([`pointing_models/`](phase1/results/pointing_models/)):

| model | median |
|---|:---:|
| sky-fixed | 0.17–0.20 |
| inertial-rotation | 0.21–0.28 |
| body-fixed-target-tracking | 0.60–0.64 |
| body-fixed-lvlh | 0.08–0.10, **not physical** |

The LVLH model's targets sit 73–91° off nadir, and it drops rotation about the boresight.

**Track B** was [pre-registered](track_b_preregistration.md) at tag `track-b-prereg`. The outcome was *shifts materially*: 0.18 → 0.28. There is one deviation from the protocol. Sentinel-3B shares Sentinel-3A's orbital plane about 140° away, never comes within 4000 km, and was declared unavailable instead of being dropped under the coverage rule.

## Limits

- **No real frames yet.** Everything above is simulated LOS over real orbits.
- **The sensor model leaves out:**
  - target brightness and detection probability;
  - star density at the limiting magnitude;
  - centroid accuracy that degrades with streak length;
  - attitude error correlated across frames;
  - lens distortion.
- **Target orbit errors** are modelled as constant over an arc.
- **SLR geometry comes from CPF predictions.** The `slr-precise` prior stands in for post-fit laser-ranging orbits.
- **Some Phase 1 results have no run record**, and the IERS table version is not recorded anywhere.

## Run

```bash
git clone https://github.com/VallabhKulkarni-09/PARALLAX.git && cd PARALLAX
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[test]"
cd phase1
python -m pytest tests -q        # 50 tests, ~25 s
python run_phase1.py             # Phase 1 synthetic sweep
```

Orbit products are not committed. [`data/MANIFEST.md`](data/MANIFEST.md) lists each file, its source and its sha256. Expected layout:

```
campaign_data/
  *.EOF                 Sentinel-3A precise orbits (observer)
  track_b/<name>/       CryoSat-2, Swarm-A/B SP3 (LEO targets)
  slr/                  ILRS CPF, one file per target
  gnss/                 IGS rapid SP3
```

```bash
# calibration study: ~4 min to parse orbits on the first run, ~4 min per run after that
python tools/calibration_study.py --observer ../campaign_data --sat S3A \
    --leo ../campaign_data/track_b --slr ../campaign_data/slr --gnss ../campaign_data/gnss \
    --cache ../campaign_data/.cache

# ground validation: simulate a session, then fit it
CPF="../campaign_data/slr/lageos1_cpf_261028_30101.dgf ../campaign_data/slr/lares_cpf_261028_30101.dgf ../campaign_data/slr/starlette_cpf_261028_30101.dgf"
python tools/ground_validation.py simulate --site graz --cpf $CPF --out results/calibration/ground_sim_obs.csv
python tools/ground_validation.py fit --site graz --cpf $CPF \
    --obs results/calibration/ground_sim_obs.csv --out results/calibration/ground_validation.md

# Phase 1 tools
python tools/schedule.py --observer ../campaign_data --sat S3A --passes 3 8
python tools/pointing_model_study.py --observer ../campaign_data --sat S3A
python tools/track_b.py --observer ../campaign_data --sat S3A \
    --target cryosat-2=L12:../campaign_data/track_b/cryosat2 \
    --target swarm-a=L47:../campaign_data/track_b/swarm-a \
    --target swarm-b=L48:../campaign_data/track_b/swarm-b \
    --unavailable "sentinel-3b=co-orbital with observer, no passes" \
    --unavailable "sentinel-6a=no data acquired" \
    --unavailable "jason-3=no data acquired"
```

**Real data.** Write the frames as `parallax-obs v1` ([`obsfile.py`](phase1/leo_obs/obsfile.py)): UTC time tags as recorded, plate-solved RA/Dec of the streak start and end, and a plate-solve flag per frame. Then run `ground_validation.py fit` against the reference orbit. Use a post-fit laser-ranging orbit, not a CPF prediction, and compare the result with a lab measurement of the camera latency.

CI runs the tests, regenerates the Phase 1 sweep, and fails if any value moves by more than 1e-4 from the committed CSV.

## Layout

```
phase1/leo_obs/
  calib.py          calibration model, layouts, Fisher information, Gauss-Newton fit, injection
  visibility.py     observability mask, low-precision Sun
  targets.py        LEO / CPF / IGS target loaders, orbit-class priors, parse cache
  interp.py         sliding Lagrange interpolation for position-only orbits
  cpf.py            ILRS CPF v1/v2 reader
  ground.py         ground-site observers
  astrometry.py     plate-solved RA/Dec <-> model-apparent LOS
  obsfile.py        observation file format
  frames.py         GPS/TAI/UTC, ITRS <-> GCRS
  sp3.py, eof.py    SP3-c/d and Sentinel-3 EOF readers
  orbits.py         circular, Hermite SP3 and RTN-offset ephemerides; pass finding; coverage
  geometry.py       light time, Lorentz aberration, tangent frames
  model.py          Phase 1 forward model and Jacobian
  pointing.py       Phase 1 pointing models
  fisher.py         Phase 1 Fisher analysis
  separability.py   closed form and Schur complement
  estimator.py, sweep.py, provenance.py
phase1/tools/       calibration_study, ground_validation, schedule, track_b, Phase 1 studies
phase1/results/     generated outputs; calibration/ holds the current model's results
```

## Conventions

- **Time** is float GPS seconds. SP3 labels are GPS; EOF, CPF and observation-file tags are UTC. Each conversion is explicit and never guessed.
- **Frame** is GCRS. Orbits are rotated from ITRS once and interpolated in GCRS.
- **`latency`** is what to add to the recorded tag to get true shutter-open time (`tag_convention: start`).
- **Residuals** are measured minus predicted, projected onto the tangent plane at mid-exposure.
- **Every results file** opens with a run record: tool, commit, parameters, and the sha256 of each input.

## Next

- Real frames from a GPS-timed camera at an SLR station, with the latency measured independently.
- Post-fit laser-ranging orbits as the reference.
- Brightness, star density and streak-length-dependent centroid noise in the sensor model.
- A scheduler built on the calibration model, with σ_latency as the objective.
- A joint fit across sensors, to keep a constellation's time tags consistent.

## Citation

```bibtex
@software{parallax2026,
  author  = {Kulkarni, Vallabh},
  title   = {PARALLAX: Separating Clock Error from Pointing Error in Space-Based Satellite Tracking},
  year    = {2026},
  url     = {https://github.com/VallabhKulkarni-09/PARALLAX},
  version = {0.1.0}
}
```

Or use [`CITATION.cff`](CITATION.cff). MIT licensed, see [LICENSE](LICENSE).
