# PARALLAX

[![tests](https://github.com/VallabhKulkarni-09/PARALLAX/actions/workflows/tests.yml/badge.svg)](https://github.com/VallabhKulkarni-09/PARALLAX/actions/workflows/tests.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python 3.12](https://img.shields.io/badge/python-3.12-blue.svg)](https://www.python.org/downloads/release/python-3120/)

Can a space-based optical tracker tell a **clock bias** from a **pointing bias** using only line-of-sight measurements of other LEO satellites? If so, which observing geometry makes that possible?

Short answer: not from one pass. From several passes, yes, provided the pointing bias holds still between them. The rest of this file gives the numbers, the assumptions behind them, and where they break.

## Problem

A target in LEO moves across the sky at about 1″ per millisecond of clock error (median of 1.01″/ms at 1.3–4.0 Mm range, [`error_budget.md`](phase1/results/error_budget.md)). A 10 ms timestamp error therefore puts the target ~10″ off along its apparent track. A 10″ camera misalignment produces the same symptom, so a single short arc cannot tell the two apart.

Model state: `x = (dt, da, dd)`, a constant clock bias plus a two-angle pointing bias. Measurements are aberrated, light-time-corrected unit LOS vectors with 0.20″ per-axis centroid noise. Separability is measured by

```
max_corr = max |ρ(dt, pointing_i)|  from inv(Fisher)
```

where 0 means fully separable and 1 means degenerate. Correlation is used because it does not depend on units; the raw condition number mixes seconds and radians and does ([`fisher.py`](phase1/leo_obs/fisher.py)).

## Mechanism

For the sky-fixed pointing model, eliminating the pointing columns from the Fisher matrix gives a closed form ([`separability.py`](phase1/leo_obs/separability.py)):

```
corr_k   = mean(g_k) / sqrt(tr Cov(g) + mean(g_k)^2)
σ_dt^-2  = N · tr Cov(g) / σ^2
```

`g` is the timing Jacobian, i.e. the target's apparent angular velocity on the sky. A constant pointing offset can only reproduce the **mean** of `g`, so timing information comes entirely from its **scatter**. One pass has a nearly constant `g` and is degenerate. Passes that see targets moving in different sky directions break the degeneracy. Inclination diversity and relative speed matter only through this effect.

## Results

Observer: Sentinel-3A precise orbit (6.08 d) unless marked synthetic. Targets: 800 km circular orbits, 60 s arcs, 20 obs/pass, 40 random draws.

| configuration | max_corr | σ_dt | source |
|---|:---:|:---:|---|
| 1 pass, 2 s arc (synthetic) | 1.000 | 19.7 ms | [`phase1_report.md`](phase1/results/phase1_report.md) |
| 1 pass, 300 s arc (synthetic) | 0.932 | 100 µs | same |
| 3 targets × 3 passes, random | 0.18 (p10–p90 0.08–0.42) | 4.9–5.3 µs | [`schedule_s3a_sky-fixed.md`](phase1/results/schedule/schedule_s3a_sky-fixed.md) |
| 3 targets × 3 passes, scheduled | 0.000–0.006 | 1.1–1.3 µs | same |
| real targets (CryoSat-2, Swarm-A/B), random | 0.282 (p10–p90 0.05–0.56) | not computed | [`track_b.md`](phase1/results/track_b.md) |

All rows use the sky-fixed pointing model. σ_dt is a Cramér–Rao bound for this 3-parameter model. It is **not** an achievable accuracy; see [Limitations](#limitations).

### The pointing model matters as much as the geometry

Median max_corr, 3 passes, random draws ([`pointing_models/`](phase1/results/pointing_models/)):

| model | median | notes |
|---|:---:|---|
| `body-fixed-lvlh` | 0.08–0.10 | **not physical**, see Limitations |
| `sky-fixed` | 0.17–0.20 | headline model, no real camera behaves this way |
| `inertial-rotation` | 0.21–0.28 | |
| `body-fixed-target-tracking` | **0.60–0.64** | closest to a slewing surveillance sensor |

Scheduling still helps under target tracking: 0.13 optimised against 0.60 random ([`schedule_s3a_body-fixed-target-tracking.md`](phase1/results/schedule/schedule_s3a_body-fixed-target-tracking.md)). Always quote the pointing model next to a separability number.

### Stars

A plate-solve prior on pointing only helps once it is tighter than ~0.05–0.08″. At normal plate-solve quality (≥0.1″), multi-pass geometry does the work in this formal model ([`star_prior_study.md`](phase1/results/star_prior_study.md)). In a real system, unmodelled errors inflate the pointing uncertainty, so stars will matter more there.

### Track B: real target orbits

[Pre-registered](track_b_preregistration.md) at tag `track-b-prereg`, before any real-target value was computed. The outcome was **shifts materially**: 0.18 → 0.28. The qualitative claim (separable at 3 passes) stands and the number is replaced.

Deviation from the protocol: Sentinel-3B had full coverage, but it shares Sentinel-3A's orbit 140° away in phase and never comes within 4000 km. It was declared unavailable instead of being dropped under the coverage rule. Sentinel-6A and Jason-3 data were not acquired.

Track B uses real **ephemerides** with simulated LOS. No real images have been processed yet.

## Calibration model

The Phase 1 numbers above come from a 3-parameter model: one clock offset and one pointing offset held constant for 6 days, perfect target orbits, instantaneous exposures, and no visibility check. [`leo_obs/calib.py`](phase1/leo_obs/calib.py) replaces that with the parameters a real sensor needs.

| piece | model |
|---|---|
| time tag | `t = t_tag + latency + drift·(t_tag − t_ref) + s·(T + dT)`, where `s` is the position in the exposure and `dT` the exposure-duration error |
| sensor | **rate track**: the target is a point and stars trail at its rate. **Sidereal**: stars are points and the target streak's two endpoints are measured |
| stars | a frame is plate-solved if its star trail is ≤ 10″. Plate-solved frames are measured against their own stars (0.1″ per frame); the rest rely on 5″ attitude knowledge plus a misalignment model |
| pointing | 3-axis rotation in the camera frame, roll included: constant, constant + once-per-orbit, or per pass with a stability prior |
| target orbits | radial/along-track/cross-track offset per target or per pass, with a prior set by the orbit product class ([`targets.py`](phase1/leo_obs/targets.py)) |
| visibility | target sunlit, ≥ 40° from the Sun, ≥ 5° above the Earth limb (space) or ≥ 20° elevation at night (ground), rate ≤ 1°/s, range limit ([`visibility.py`](phase1/leo_obs/visibility.py)) |
| targets | real orbits: S3A observer; CryoSat-2 and Swarm-A/B (ESA POD), 10 laser-ranging satellites (ILRS CPF), 32 GPS satellites (IGS rapid) |

Results for 3 targets × 3 arcs, 40 paired draws ([`calibration_study.md`](phase1/results/calibration/calibration_study.md)). σ_latency is a Cramér–Rao bound with every other parameter fitted alongside it.

| finding | numbers |
|---|---|
| Sidereal tracking with streak endpoints beats rate tracking for LEO targets | median σ_latency 27 µs vs 699 µs. Only 8% of rate-track LEO frames keep usable stars |
| Rate tracking needs pass-to-pass pointing stability ≤ 1″ to reach 1 ms | 0.3″: 718 µs, 1″: 887 µs, 3″: 1.55 ms, 10″: 3.0 ms, unconstrained: 10.6 ms |
| Target orbits must be precise | errors independent per pass: TLE-class 1.96 ms vs laser-ranging-grade 27 µs. Precise orbits cost ~nothing vs perfect ones |
| GNSS targets mainly help rate-track sensors | they keep 59% of frames plate-solved, but their slow motion carries less timing signal (189 µs vs 27 µs sidereal) |

The model was checked three ways:
- **Noise-free injection:** recovers every parameter to ~2×10⁻³ σ.
- **Monte Carlo:** the scatter of 25 noisy fits matches the predicted covariance to within the expected sampling error, with χ²/dof ≈ 1.
- **Ground pipeline:** [`ground_validation.md`](phase1/results/calibration/ground_validation.md) runs end to end on a simulated Graz telescope observing LAGEOS-1, LARES and Starlette. It recovers a 12.5 ms latency to 12.54 ± 0.05 ms. Across 7 seeds the latency z-scores were +0.67, +0.03, −0.26, +0.32, −2.61, −0.84 and −0.90. The same check shows that skipping the annual-aberration conversion of plate-solved RA/Dec leaves 11.8″ residuals and biases the latency by 1.8 ms.

## Limitations

These are the assumptions most likely to move the numbers, roughly in order of impact.

1. **The Phase 1 tables above predate the calibration model.** They keep constant pointing, perfect target orbits, instantaneous exposures and no visibility mask. Use [`calibration_study.md`](phase1/results/calibration/calibration_study.md) for design decisions.
2. **No real images yet.** The ground-validation tool reads a documented observation format ([`obsfile.py`](phase1/leo_obs/obsfile.py)). Every run so far is simulated.
3. **The calibration model leaves out:**
   - target brightness and detection probability;
   - star density at the limiting magnitude;
   - attitude error correlated from frame to frame;
   - lens distortion;
   - endpoint centroid degrading with streak length;
   - orbit errors that vary within an arc.
4. **Orbit priors are class assumptions.** Replace them with the stated accuracy of the products in use. The SLR geometry comes from CPF *predictions*, and the `slr-precise` prior stands in for post-fit laser-ranging orbits.
5. **`body-fixed-lvlh` cannot see its targets.** They sit 73–91° off nadir, and rotation about the boresight is dropped. Ignore its row in the pointing-model table.
6. **Provenance is incomplete.** The calibration results carry `+dirty` stamps until the new code is committed and the tools re-run. Several Phase 1 results have no run record, and the IERS table version is not recorded.

## Quick start

```bash
git clone https://github.com/VallabhKulkarni-09/PARALLAX.git
cd PARALLAX
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[test]"
cd phase1

python -m pytest tests -q          # 50 tests, ~20 s
python run_phase1.py               # synthetic sweep -> results/phase1_*
```

Orbit products are not in the repo. Filenames and sources are listed in [`data/MANIFEST.md`](data/MANIFEST.md). Put the Sentinel-3A EOFs in `campaign_data/`, the Track B targets in `campaign_data/track_b/<name>/`, the CPF files in `campaign_data/slr/` and the IGS orbits in `campaign_data/gnss/`.

```bash
# pass schedule for a real observer
python tools/schedule.py --observer ../campaign_data --sat S3A --passes 3 8 \
    --pointing-model body-fixed-target-tracking --out results/my_schedule.md

# synthetic observer, no data needed
python tools/schedule.py --passes 3 --out results/my_schedule.md

# random-draw baseline and pointing-model comparison
python tools/pass_selection_study.py --observer ../campaign_data --sat S3A --draws 40
python tools/pointing_model_study.py --observer ../campaign_data --sat S3A

# Track B: every candidate must be supplied or declared unavailable
python tools/track_b.py --observer ../campaign_data --sat S3A \
    --target cryosat-2=L12:../campaign_data/track_b/cryosat2 \
    --target swarm-a=L47:../campaign_data/track_b/swarm-a \
    --target swarm-b=L48:../campaign_data/track_b/swarm-b \
    --unavailable "sentinel-3b=co-orbital with observer, no passes" \
    --unavailable "sentinel-6a=no data acquired" \
    --unavailable "jason-3=no data acquired"
```

```bash
# calibration study (real S3A observer; LEO, SLR and GNSS targets)
python tools/calibration_study.py --observer ../campaign_data --sat S3A \
    --leo ../campaign_data/track_b --slr ../campaign_data/slr --gnss ../campaign_data/gnss \
    --cache ../campaign_data/.cache          # ~4 min first run to parse orbits, then ~4 min

# ground validation: simulate a Graz telescope session, then fit it
CPF="../campaign_data/slr/lageos1_cpf_261028_30101.dgf ../campaign_data/slr/lares_cpf_261028_30101.dgf ../campaign_data/slr/starlette_cpf_261028_30101.dgf"
python tools/ground_validation.py simulate --site graz --cpf $CPF --out results/calibration/ground_sim_obs.csv
python tools/ground_validation.py fit --site graz --cpf $CPF \
    --obs results/calibration/ground_sim_obs.csv --out results/calibration/ground_validation.md
```

To fit real frames, write them in the `parallax-obs v1` format ([`obsfile.py`](phase1/leo_obs/obsfile.py)): UTC time tags as recorded, plate-solved RA/Dec of the streak start and end, and the plate-solve flag per frame. Then run `fit` against the reference orbit.

CI runs the tests, regenerates the synthetic sweep, and fails if any value drifts by more than 1e-4 from the committed CSV ([`check_drift.py`](phase1/tools/check_drift.py)).

## Layout

```
phase1/
  leo_obs/            library, ~3.7k lines
    frames.py         GPS/TAI/UTC handling, ITRS -> GCRS (astropy)
    sp3.py, eof.py    SP3-c/d and Sentinel-3 EOF readers -> SI, ECEF
    orbits.py         circular and SP3 ephemerides (cubic Hermite), pass finding, coverage checks
    geometry.py       light-time solve, Lorentz aberration and its derivative, tangent frames
    model.py          forward model, residuals, analytic timing Jacobian
    pointing.py       sky-fixed, inertial-rotation, body-fixed (LVLH, target-tracking)
    fisher.py         Fisher matrix, correlation, CRLB
    separability.py   closed form (sky-fixed) and Schur complement (any model)
    estimator.py      Gauss-Newton, used only to check CRLB consistency
    sweep.py          scenarios and controlled studies
    provenance.py     run-record headers (commit, params, input sha256)
    calib.py          calibration model: time tag, streaks, plate-solve modes, pointing, target orbits, fit
    visibility.py     observability mask: sunlit, Sun exclusion, limb/elevation, rate, range
    targets.py        target loaders (LEO SP3, ILRS CPF, IGS SP3) and orbit-class priors
    interp.py         Lagrange interpolation for position-only products (GNSS, CPF)
    cpf.py            ILRS CPF v1/v2 reader
    ground.py         ground-site observers
    astrometry.py     plate-solved RA/Dec <-> model-apparent LOS (annual aberration)
    obsfile.py        observation file format for real or simulated frames
  tools/              study drivers, scheduler, Track B, drift check
  tests/              pytest
  results/            generated outputs, each traceable to a tool
docs/                 QUICKSTART.md, RESULTS.md
track_b_preregistration.md
```

## Conventions

- Time: float GPS seconds. SP3 labels are GPS time and EOF labels are UTC; each is converted explicitly and never guessed.
- Frame: GCRS. Positions are converted from ITRS once and interpolated in GCRS.
- Clock bias: `true time = recorded time + dt`. It shifts both observer and target states.
- Aberration: the model LOS uses the geocentric observer velocity. Plate-solved RA/Dec are converted to that convention with the full barycentric velocity ([`astrometry.py`](phase1/leo_obs/astrometry.py)); skipping this step leaves ~20″ residuals.
- Time tag: `t_tag` is the recorded tag; `latency` is what to add to get the true shutter-open time (`tag_convention: start`).
- Residual: observed minus predicted, projected onto the local tangent plane.

## Roadmap

Done: time-tag and streak model, plate-solve modes, pointing-stability and orbit-quality requirements, real LEO/SLR/GNSS targets with a visibility mask, and a ground-validation pipeline with its own file format.

Next:
- Process real frames: a GPS-timed camera on a telescope at an SLR station, with the camera latency measured independently in the lab.
- Use post-fit laser-ranging orbits instead of CPF predictions for the reference.
- Add target brightness, star density and streak-length-dependent centroid noise to the sensor model.
- Move the scheduler onto the calibration model, with σ_latency as its objective.
- Fit several sensors jointly, to keep a constellation's time tags consistent.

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
