# PARALLAX

[![tests](https://github.com/VallabhKulkarni-09/PARALLAX/actions/workflows/tests.yml/badge.svg)](https://github.com/VallabhKulkarni-09/PARALLAX/actions/workflows/tests.yml)

**Separating clock error from pointing error in space-based satellite tracking.**

## The problem

When one satellite photographs another satellite, the measured position can be
off by tens of arcseconds. A well-characterised ground-based telescope tracking
the same object typically reaches one to two arcseconds. At a range of
500–1,000 km, 30 arcseconds is roughly 75–150 metres of error on a single
observation.

Two different faults produce almost the same symptom:

- **A clock error.** The camera records the wrong instant. The target is moving
  at several kilometres per second, so it appears shifted along its direction of
  motion.
- **A pointing error.** The camera is aimed slightly wrong. The whole image,
  stars included, shifts together.

From one photograph these are nearly indistinguishable. The question this
project answers is precise: using line-of-sight measurements alone, can a timing
error and a pointing error be separated, and what observing geometry makes that
possible?

## What this project does

The analysis is measurement-level. It does not render images, detect streaks, or
plate-solve. It builds the line-of-sight geometry between an observer satellite
and a set of target satellites, forms the Fisher information matrix for a joint
fit of one timing bias and two pointing-bias angles, and reports how strongly
those parameters are correlated.

The observer orbit is real: six days of Sentinel-3A precise ephemerides from
Copernicus Data Space. The targets are synthetic circular orbits, varied
deliberately so that geometry can be controlled. A separate validation run uses
real CryoSat-2 precise orbits as a second observer.

## Main result

The headline metric is `max_corr`, the correlation between the timing parameter
and the pointing parameters. A value of 0 means they are independent and can be
solved separately. A value of 1 means they cannot be told apart.

| configuration | max_corr |
|---|---|
| one pass, 2 s arc | 1.0000 |
| one pass, 300 s arc | 0.9888 |
| three passes per target, median over 40 random pass draws | 0.18 (p10 0.08, p90 0.42) |
| eight passes per target, median | 0.11 (p10 0.05, p90 0.24) |

A single pass cannot separate the two errors at any arc length tested. Multiple
passes over multiple targets can, but the result depends strongly on which passes
are scheduled. The median is reported with its distribution because one pass
selection can differ from the median by a factor of several.

### Chosen passes instead of random ones

`tools/schedule.py` picks the passes (greedy selection, then swaps) from the
same candidate lists the random draws use, and re-checks the result with the
full Fisher analysis. On the Sentinel-3A campaign, 3 passes per target:

| pointing model | random median max_corr | optimised max_corr | σ_dt random median → optimised |
|---|---|---|---|
| sky-fixed (published baseline) | 0.17–0.20 | 0.000–0.006 | 4.9–5.3 µs → 1.1–1.3 µs |
| inertial rotation | 0.21–0.28 | 0.001–0.014 | 4.9–5.3 µs → 1.5–1.8 µs |
| camera-fixed, nadir-pointing | 0.08–0.10 | 0.005–0.012 | 4.8–4.9 µs → 2.3–2.6 µs |
| camera-fixed, target-tracking | 0.60–0.64 | 0.13–0.14 | 5.7–6.3 µs → 1.1–1.2 µs |

Ranges span the four target-inclination sets. Under every pointing model the
optimised schedule beats every one of the 40 random draws, and it also tightens
the timing bound. Full tables, including 8 passes and the chosen pass epochs,
are in `phase1/results/schedule/`. These are formal bounds on exact orbits;
treat the gap to the random median as scheduling headroom, not as delivered
accuracy.

Three candidate explanations were tested and did not survive their controls:
target inclination diversity, relative velocity, and simply observing for a
longer campaign. Pass selection remains the first-order variable. For the
current sky-fixed pointing model, its mechanism has a closed form: timing
separates from pointing when the apparent tangent-plane angular-velocity vector
varies across the observations. A constant pointing offset can absorb its mean,
but not its scatter. With equal noise, timing information is proportional to
`N * trace(Cov(g))`, where `g` is the timing Jacobian column. For each axis,
`corr = |mean g| / sqrt(trace Cov(g) + mean g²)`; this reproduces every default
scenario to four decimals (`phase1/results/geometry_explanation.md`). Clustered
passes repeat almost the same sky motion, which is why they stay degenerate,
and inclination, node and relative speed matter only through this scatter. For
other pointing models the same idea holds as a Schur complement: timing is
separable to the extent its signature is not reproducible by the pointing
columns (`leo_obs.separability.general_separability`).

### Pointing-error model matters

The result depends on how the pointing error is modelled. On Sentinel-3A with
random 3-pass draws, the median is 0.17–0.20 for the published sky-fixed
offset, 0.08–0.10 for a camera mounting error on a nadir-pointing spacecraft,
and 0.60–0.64 for a camera that tracks the target. A tracking camera turns with
the target, so a mounting error in its frame looks much more like a clock
error. Tables: `phase1/results/pointing_models/`.

### Stars and the error budget

A star-solution prior on pointing changes the formal result only once it is
tighter than about 0.05″, because the target data already constrain pointing to
roughly 0.08″ (`phase1/results/star_prior_study.md`). At the simulated
1,300–4,000 km ranges, a clock bias moves the target about 1″ per millisecond
(up to 2″). A 10 ms clock error is therefore 10–20″, the scale quoted at the top
of this README, while 10 m of orbit error is under 2″
(`phase1/results/error_budget.md`).

## How the measurement works

For each observation the forward model applies light-time correction and
special-relativistic aberration in GCRS, then a pointing bias fixed in the local
tangent frame. A central-difference Jacobian maps the three fitted parameters
(timing bias, two pointing angles) to the two-component line-of-sight residual.
The Fisher matrix is assembled from those Jacobians and the stated centroid
noise, and the parameter correlation matrix is taken from its inverse.

`max_corr` is the largest absolute off-diagonal term between timing and pointing.
A scale-explicit condition number (`kappa_scaled`) is kept as a secondary metric.
The raw condition number is not used as a headline because it mixes seconds and
radians and depends on the choice of units.

## Repository structure

```
PARALLAX/
├── README.md
├── requirements.txt
└── phase1/
    ├── leo_obs/        Library: orbits, frames, geometry, forward model,
    │                   Fisher analysis, estimator, SP3/EOF readers
    ├── tools/          Real-observer and pass-selection drivers
    ├── tests/          50 tests covering the readers, frames, model,
    │                   Fisher analysis, and sweep behaviour
    └── results/        Generated tables and figures
```

The `phase1` name refers to the scope of this stage: measurement-level
observability, before any image processing.

## Installation

```bash
git clone https://github.com/VallabhKulkarni-09/PARALLAX.git
cd PARALLAX
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

`pip install -e .` also works and installs the `leo_obs` package.
Python 3.12 is recommended. The pinned versions are the ones the results were
produced with.

## Usage

Run the test suite and the synthetic sweep:

```bash
cd phase1
python -m pytest tests -q
python run_phase1.py
```

`run_phase1.py` writes the sweep table, the report, and the figures to
`phase1/results/`.

To run with a real observer, pass one or more SP3 or Sentinel-3 EOF files, or a
directory containing them:

```bash
python tools/run_real_observer.py --sat S3A --controlled --pass-sampling /path/to/campaign_data
python tools/pass_selection_study.py --observer /path/to/campaign_data --sat S3A --draws 40 --passes 3 8
python tools/window_vs_spread_study.py --observer /path/to/campaign_data --sat S3A
python tools/pointing_model_study.py --observer /path/to/campaign_data --sat S3A --passes 3 8
python tools/schedule.py --observer /path/to/campaign_data --sat S3A --pointing-model sky-fixed
python tools/synthetic_studies.py          # geometry explanation, star prior, error budget
```

Results written by the newer tools start with a run record: git commit, input
file SHA-256s, seeds and parameters.

The file format is detected from the content. Sentinel-3 EOF timestamps are UTC
and are handled separately from the GPS labels used by SP3.

## Data sources

Raw orbit products are not included in this repository.

- **Sentinel-3A** precise orbits (`S3A_OPER_AUX_POEORB_*.EOF`): Copernicus Data
  Space, free account required.
- **CryoSat-2** precise orbits (SP3): ESA Navigation Support Office, available
  without a login.

The recorded results in `phase1/results/` were produced from these products and
can be regenerated once the files are present. The exact filenames and validity
windows used are listed in [`data/MANIFEST.md`](data/MANIFEST.md), so every
recorded number is traceable to a specific product.

## Assumptions

These are stated explicitly because they set the scale of the result:

- The headline uses a pointing bias constant in the local tangent frame. This is
  **not** the conservative choice: a mounting error on a target-tracking camera
  is about three times more correlated with timing (median 0.60 against 0.18).
  Quote the pointing model with any number.
- Centroid noise is isotropic and Gaussian, 0.20 arcseconds per axis by default,
  and is swept separately.
- Orbits are exact in the synthetic sweeps. Real ephemeris error enters only in
  the real-observer runs and is not propagated into the formal bound.
- Aberration is applied in GCRS with the observer's geocentric velocity.
- Own-position error is an injected assumption, 0–10 m swept, not a measured
  value.

## Limitations

- The targets are synthetic. The real data validates the observer and geometry
  side, not a fully real LEO-to-LEO measurement. The real-target test (Track B)
  is pre-registered in `track_b_preregistration.md` (tag `track-b-prereg`) and
  implemented in `tools/track_b.py`, but has not run: it needs the target
  ephemerides listed in `data/MANIFEST.md`.
- The real Sentinel-3A campaign covers one six-day window. Random-pass
  distributions are wide, so no single value should be read as typical of a
  mission.
- The Cramér–Rao bound is formal. Orbit error, attitude error, and distortion are
  not included. The numbers rank geometries; they are not a system-level timing
  or accuracy promise.
- The closed-form geometry result applies to the current sky-fixed pointing
  model. It must be generalised and revalidated for inertial and body-fixed
  camera-error models.

## License

Released under the MIT License. See [`LICENSE`](LICENSE).

## Author

Vallabh Kulkarni
