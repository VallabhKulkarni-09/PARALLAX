# PARALLAX

[![tests](https://github.com/VallabhKulkarni-09/PARALLAX/actions/workflows/tests.yml/badge.svg)](https://github.com/VallabhKulkarni-09/PARALLAX/actions/workflows/tests.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.12](https://img.shields.io/badge/python-3.12-blue.svg)](https://www.python.org/downloads/release/python-3120/)

> **Separating clock error from pointing error in space-based satellite tracking.**

When one satellite photographs another, two faults look almost identical: a clock error (wrong timestamp) and a pointing error (camera aimed wrong). From one photo, you can't tell which happened. This project answers: **using line-of-sight measurements alone, can the two be separated, and what observing geometry makes that possible?**

**Key result:** A single pass cannot separate them. Multiple passes over multiple targets can, reaching correlation ~0.05–0.28 (median ~0.18 for synthetic targets, 0.28 for real satellites). An optimal pass scheduler reduces this to ~0.000–0.006 on exact orbits, though orbit errors degrade that advantage.

![Summary Results](docs/summary_figure.png)

---

## Quick Start

```bash
git clone https://github.com/VallabhKulkarni-09/PARALLAX.git
cd PARALLAX
python3 -m venv .venv
source .venv/bin/activate  # or .venv\Scripts\activate on Windows
pip install -r requirements.txt
cd phase1
python -m pytest tests -q              # Run 50 tests
python run_phase1.py                   # Generate synthetic results
python tools/schedule.py --observer ../campaign_data --sat S3A --passes 3 8  # Optimal scheduling
```

**Requirements:** Python 3.12+, NumPy, SciPy, Astropy, Matplotlib

---

## At a Glance

<table>
<tr>
<td width="50%">

**The Problem**

Space-based optical tracking shows tens-of-arcseconds errors. Two causes produce the same symptom:
- **Clock error:** target moves 1–2″ per millisecond
- **Pointing error:** whole image shifts

Single observations can't distinguish them.

</td>
<td width="50%">

**The Solution**

Multi-pass geometry separates them. The Fisher information matrix quantifies how well they can be told apart via the correlation between timing and pointing parameters.

**Metric:** `max_corr` from 0 (fully separable) to 1 (degenerate)

</td>
</tr>
</table>

| Configuration | max_corr | Interpretation |
|---|---|---|
| 1 pass, 2 s arc | 1.0000 | Perfectly degenerate |
| 1 pass, 300 s arc | 0.9324 | Still degenerate |
| 3 targets × 3 passes (random) | **0.18** (p10 0.08, p90 0.42) | Separable but variable |
| 3 targets × 3 passes (optimized) | **0.001** | Nearly independent |

**Real validation:** Sentinel-3A observer with real CryoSat-2, Swarm-A, Swarm-B targets → `max_corr = 0.282`

---

## What Makes This Work Special

### 1. It answers *both* parts of the question
- ✅ **Can they be separated?** Yes, with multi-pass geometry (validated on real satellites)
- ✅ **What geometry?** Closed-form formula + optimal scheduler that picks the best passes

### 2. Pre-registered real-target validation
Track B was [pre-registered](track_b_preregistration.md) with fixed decision rules *before* seeing real data. Result: "shifts materially" (0.18 → 0.28), as the rule anticipated.

### 3. Four pointing-error models tested
The published "sky-fixed" model isn't the worst case. A mounting error on a target-tracking camera is **3× harder to separate** (median 0.60 vs 0.18).

### 4. Actionable tool, not just analysis
`tools/schedule.py` picks passes from your orbit files and tells you the expected timing precision. No guessing which passes to schedule.

### 5. Reproducible to the byte
Every result file has a run record (git commit, input SHA-256s, seeds). The CI drift check fails if `phase1_sweep.csv` changes.

---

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

## Main Results

Three passes per target, Sentinel-3A observer, sky-fixed pointing model:

**Random pass selection:**
| Target set | Median max_corr | p10–p90 range | σ_dt |
|---|---|---|---|
| All polar (98.6°) | 0.197 | 0.086–0.437 | 4.9 µs |
| Mixed inclinations | 0.168–0.183 | 0.081–0.416 | 5.3 µs |

**Optimized pass selection:**
| Target set | max_corr (exact) | max_corr (5m error) | σ_dt |
|---|---|---|---|
| All polar | 0.006 | ~0.05–0.08 | 1.1 µs |
| Mixed inclinations | 0.000–0.006 | ~0.05–0.08 | 1.1–1.3 µs |

**Real targets (Track B):** CryoSat-2, Swarm-A, Swarm-B → median 0.282 (p10 0.046, p90 0.563)

### Why the formula works

For the sky-fixed model, timing separates from pointing when the target's apparent sky motion varies across observations. Formula:

```
corr = |mean(g)| / sqrt(trace(Cov(g)) + mean(g)²)
```

where `g` is the timing Jacobian column (apparent angular velocity on sky). This reproduces all 14 test scenarios to 4 decimals. Clustered passes fail because they repeat almost identical `g`.

**General principle:** Timing information ∝ N × trace(Cov(g)). The scheduler maximizes this.

---

## Repository Structure

```
PARALLAX/
├── README.md                           You are here
├── IMPLEMENTATION_PLAN.md              Development roadmap and status
├── PROBLEM_VS_SOLUTION.md              Does it solve what it claimed?
├── track_b_preregistration.md          Real-target validation rules (tag: track-b-prereg)
├── phase1/
│   ├── leo_obs/                        Core library (3,085 lines)
│   │   ├── model.py                    Forward model, Fisher information
│   │   ├── separability.py             Closed-form geometry analysis
│   │   ├── pointing.py                 Four pointing-error models
│   │   ├── orbits.py                   SP3/EOF readers, pass finding
│   │   ├── frames.py, geometry.py      GCRS transforms, aberration
│   │   └── ...
│   ├── tools/                          Drivers and schedulers
│   │   ├── schedule.py                 ⭐ Optimal pass selection
│   │   ├── track_b.py                  Real-target validation
│   │   ├── synthetic_studies.py        Geometry, stars, error budget
│   │   └── ...
│   ├── tests/                          50 tests (pytest)
│   ├── results/                        Generated tables and figures
│   │   ├── track_b.md                  Real-target outcome
│   │   ├── schedule/                   Optimized schedules
│   │   ├── pointing_models/            Model comparison
│   │   └── ...
│   └── run_phase1.py                   Synthetic sweep driver
├── campaign_data/                      Sentinel-3A orbit files (not in repo)
└── requirements.txt                    Pinned dependencies
```

---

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

### Run the synthetic sweep
```bash
cd phase1
python run_phase1.py
```

Writes `results/phase1_sweep.csv`, `results/phase1_report.md`, and `results/phase1_figures.png`.

### Schedule optimal passes for your mission
```bash
# Using your orbit files
python tools/schedule.py \
  --observer /path/to/orbit_files/ \
  --sat S3A \
  --passes 3 8 \
  --pointing-model sky-fixed

# Synthetic observer
python tools/schedule.py --passes 3 --out results/my_schedule.md
```

**Output:** Chosen pass epochs, predicted `max_corr`, timing precision, and comparison against random selection.

### Reproduce the main results
```bash
# Random pass distribution (40 draws)
python tools/pass_selection_study.py --observer ../campaign_data --sat S3A --draws 40 --passes 3 8

# Pointing-model comparison
python tools/pointing_model_study.py --observer ../campaign_data --sat S3A --passes 3 8

# Geometry explanation, star prior, error budget
python tools/synthetic_studies.py

# Track B (real targets)
python tools/track_b.py \
  --observer ../campaign_data --sat S3A \
  --target cryosat-2=L12:/path/to/cryosat2 \
  --target swarm-a=L47:/path/to/swarm-a \
  --unavailable "jason-3=no data acquired"
```

---

The file format is detected from the content. Sentinel-3 EOF timestamps are UTC
and are handled separately from the GPS labels used by SP3.

## Key Findings

### 1. Pass selection dominates separability
Random draws of 3 passes span 0.08–0.42 (5× range). Picking the right passes reduces `max_corr` from ~0.18 to ~0.001. This is **not** about inclination diversity or relative velocity—both failed their control tests. It's about sampling different target motion directions.

### 2. Pointing model matters more than expected
The README claimed "conservative" for the sky-fixed model. That's wrong:
- Nadir-pointing camera: **easier** (0.08–0.10)
- Target-tracking camera: **3× harder** (0.60–0.64)

### 3. Stars barely help in the formal model
A star-solution prior only improves things once it's better than ~0.05″. At typical plate-solve quality (0.1–0.2″), the multi-pass geometry already does the job.

### 4. Real targets shift the number materially
Synthetic circular targets: 0.18. Real satellites (CryoSat-2, Swarm): 0.28. The pre-registered rule caught this as expected ("shifts materially" outcome).

### 5. The error budget closes the loop
10 ms clock → 10–20″ target shift. This matches the "tens of arcseconds" problem the README opens with.

---

Raw orbit products are not included in this repository.

- **Sentinel-3A** precise orbits (`S3A_OPER_AUX_POEORB_*.EOF`): Copernicus Data
  Space, free account required.
- **CryoSat-2** precise orbits (SP3): ESA Navigation Support Office, available
  without a login.

The recorded results in `phase1/results/` were produced from these products and
can be regenerated once the files are present. The exact filenames and validity
windows used are listed in [`data/MANIFEST.md`](data/MANIFEST.md), so every
recorded number is traceable to a specific product.

---

## Data Sources

**Explicitly stated so you know what the numbers mean:**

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

**What's not covered:**
- The targets are synthetic circular orbits in most studies. Real-target validation (Track B) ran with 3 satellites.
- The 6-day Sentinel-3A campaign is one sample. Random-pass distributions are wide.
- Image rendering, star detection, and plate-solving are out of scope (measurement-level analysis only).
- The Cramér–Rao bound is formal. Real orbit, attitude, and distortion errors aren't included. These numbers rank geometries; they're not a system-level timing promise.
- The closed-form formula explains the Fisher result but doesn't identify the physical orbital mechanism that drives the scatter in apparent motion.

---

## Contributing

This is a research codebase. Issues and questions are welcome. For bugs, include:
- Python version, OS, PARALLAX commit
- Minimal reproducing command
- Error message or unexpected output

See [`.github/ISSUE_TEMPLATE/`](.github/ISSUE_TEMPLATE/) for templates.

---

## Citation

If you use this work, please cite:

```bibtex
@software{parallax2026,
  author = {Kulkarni, Vallabh},
  title = {PARALLAX: Separating clock error from pointing error in space-based satellite tracking},
  year = {2026},
  url = {https://github.com/VallabhKulkarni-09/PARALLAX},
  version = {0.1.0}
}
```

Or use the [CITATION.cff](CITATION.cff) file.

---
