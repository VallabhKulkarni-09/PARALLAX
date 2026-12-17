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

## Limitations

These are the assumptions most likely to move the numbers, roughly in order of impact.

1. **Pointing is constant over the whole campaign.** One bias is fitted over 6 days. Multi-pass separability depends on this. Thermoelastic misalignment that varies per orbit or per pass pushes the problem back toward the single-pass degenerate case. The pointing-stability requirement has not been derived yet.
2. **Target along-track ephemeris error is not in the state vector.** Along-track error δs looks like a clock error `dt ≈ δs / v`. A 5 m offset common to all targets already biases dt by 0.15 ms ([`error_budget.md`](phase1/results/error_budget.md)), which is ~100× the scheduled σ_dt. Calibration targets need cm-level orbits (SLR or GNSS-POD satellites). TLE-class targets will not work.
3. **No observability mask.** Pass finding only checks range < 4000 km. Target illumination, Sun exclusion, limiting magnitude and trail rate are not modelled, so the scheduler can choose passes that produce no data.
4. **`body-fixed-lvlh` cannot see its targets.** They sit 73–91° off nadir, and rotation about the boresight is dropped even though it is the dominant degree of freedom at that angle. Ignore its row until it is rebuilt as an off-nadir mount with all three rotations.
5. **Exposure timing is not modelled.** Observations are instantaneous. Shutter latency and the exposure-midpoint convention are the usual physical source of a constant clock bias, and they belong in the forward model.
6. **Provenance is incomplete.** Only `track_b.md` was generated from a clean commit. Several results carry `+dirty` stamps or no run record, and the IERS table version is not recorded.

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

Orbit products are not in the repo. Filenames and sources are listed in [`data/MANIFEST.md`](data/MANIFEST.md). Put the Sentinel-3A EOFs in `campaign_data/` and the targets in `campaign_data/track_b/<name>/`.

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

CI runs the tests, regenerates the synthetic sweep, and fails if any value drifts by more than 1e-4 from the committed CSV ([`check_drift.py`](phase1/tools/check_drift.py)).

## Layout

```
phase1/
  leo_obs/            library, ~2.4k lines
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
- Aberration: geocentric observer velocity only. The annual term is common-mode with the star field.
- Residual: observed minus predicted, projected onto the local tangent plane.

## Roadmap

- Add per-pass or per-orbit-harmonic pointing terms and per-target along-track nuisance parameters, then report σ_dt as a function of pointing stability and target orbit quality.
- Add an observability mask (sunlit target, Sun exclusion, magnitude, trail rate) to pass finding and the scheduler.
- Change the scheduler objective from max_corr to σ_dt plus a systematic-bias budget.
- Run on real images: SLR-tracked targets, with an exposure-midpoint timing model.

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
