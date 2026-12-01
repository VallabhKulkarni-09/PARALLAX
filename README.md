<div align="center">

# 🛰️ PARALLAX

**Separating Clock Error from Pointing Error in Space-Based Satellite Tracking**

[![tests](https://github.com/VallabhKulkarni-09/PARALLAX/actions/workflows/tests.yml/badge.svg)](https://github.com/VallabhKulkarni-09/PARALLAX/actions/workflows/tests.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.12](https://img.shields.io/badge/python-3.12-blue.svg)](https://www.python.org/downloads/release/python-3120/)

[Quick Start](#-quick-start) • [Key Results](#-key-results) • [Documentation](docs/QUICKSTART.md) • [Citation](#-citation)

</div>

---

## 🎯 The Problem

When one satellite photographs another, the measured position can be off by **tens of arcseconds** (75–150 meters at typical LEO ranges). Two different faults produce nearly identical symptoms:

<table>
<tr>
<td width="50%" align="center">

**⏱️ Clock Error**

Camera records the wrong timestamp.  
Target appears shifted along its motion.  
*(moving at ~7 km/s)*

</td>
<td width="50%" align="center">

**📐 Pointing Error**

Camera is aimed slightly wrong.  
Entire image (stars included) shifts.  
*(mounting/attitude error)*

</td>
</tr>
</table>

**The Question:** Using line-of-sight measurements alone, can these two errors be separated? What observing geometry makes that possible?

---

## 🔬 The Solution

This project uses **Fisher information analysis** on multi-pass, multi-target observations to quantify parameter correlation. When timing and pointing errors are strongly correlated (correlation → 1.0), they're indistinguishable. When weakly correlated (→ 0.0), they're separable.

![Validation Results](docs/summary_figure.png)

**Key Finding:** Single-pass observations are degenerate (correlation = 1.0). Multi-pass geometry can achieve correlation as low as **0.001** with optimal pass selection, though real targets show **0.28** due to orbital constraints.

---

## ⚡ Quick Start

```bash
git clone https://github.com/VallabhKulkarni-09/PARALLAX.git
cd PARALLAX
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cd phase1

# Run test suite (50 tests)
python -m pytest tests -q

# Generate synthetic results
python run_phase1.py

# Optimal pass scheduling for your mission
python tools/schedule.py --observer ../campaign_data --sat S3A --passes 3 8
```

**Requirements:** Python 3.12+, NumPy, SciPy, Astropy, Matplotlib

📖 **New here?** See [Quick Start Guide](docs/QUICKSTART.md) for detailed walkthrough.

---

## 📊 Key Results

| Configuration | max_corr | Timing Precision | Interpretation |
|---|:---:|:---:|---|
| 1 pass, 2 s arc | 1.000 | — | Perfectly degenerate |
| 1 pass, 300 s arc | 0.932 | — | Still degenerate |
| 3 targets × 3 passes (random) | **0.18** *(0.08–0.42)* | 5.3 µs | Separable but variable |
| 3 targets × 3 passes (optimized) | **0.001** | 1.1 µs | Nearly independent |
| **Real targets (Track B)** | **0.282** *(0.05–0.56)* | 3.9 µs | Validated on CryoSat-2, Swarm satellites |

> **Metric:** `max_corr` measures parameter correlation from 0 (fully separable) to 1 (indistinguishable)

---

## ✨ What Makes This Special

<table>
<tr>
<td width="33%">

### 🎯 Complete Answer
Answers **both** parts:
- ✅ Can they be separated?
- ✅ What geometry achieves it?

Includes closed-form formula + optimal scheduler.

</td>
<td width="33%">

### 🔬 Pre-Registered Validation
Track B validation was [pre-registered](track_b_preregistration.md) with fixed decision rules **before** seeing real data.

**Result:** "shifts materially"  
*(0.18 → 0.28, as anticipated)*

</td>
<td width="33%">

### 🛠️ Production Ready
- 50 passing tests with CI
- Byte-reproducible results
- Full provenance tracking
- Optimal pass scheduler ready to use

</td>
</tr>
</table>

### 📐 Four Pointing Models Tested

The commonly-used "sky-fixed" model **isn't the worst case**:

| Model | Median max_corr | Difficulty |
|---|:---:|---|
| Nadir-pointing camera | 0.08 | ✅ Easiest to separate |
| Sky-fixed (inertial) | 0.18 | Baseline |
| Inertial rotation | 0.21 | Slightly harder |
| Target-tracking camera | **0.60** | ⚠️ **3× harder** |

**Takeaway:** Quote the pointing model with any separability number.

---

## 🗂️ Repository Structure

```
PARALLAX/
├── 📄 README.md                        You are here
├── 📋 track_b_preregistration.md       Real-target validation protocol (tag: track-b-prereg)
├── 📁 phase1/                          Core analysis (Phase 1)
│   ├── leo_obs/                        Python library (3,085 lines)
│   │   ├── model.py                    Forward model, Fisher information
│   │   ├── separability.py             Closed-form geometry analysis
│   │   ├── pointing.py                 Four pointing-error models
│   │   ├── orbits.py                   SP3/EOF readers, pass finding
│   │   └── frames.py, geometry.py      Coordinate transforms
│   ├── tools/                          Analysis drivers
│   │   ├── schedule.py                 ⭐ Optimal pass selection
│   │   ├── track_b.py                  Real-target validation
│   │   └── synthetic_studies.py        Geometry/star/error studies
│   ├── tests/                          50 unit tests (pytest)
│   ├── results/                        Generated outputs
│   │   ├── track_b.md                  Real-target outcome
│   │   ├── schedule/                   Optimized schedules
│   │   └── phase1_sweep.csv            Synthetic parameter sweep
│   └── run_phase1.py                   Main synthetic driver
├── 📁 campaign_data/                   Sentinel-3A orbit files (not in repo)
├── 📁 docs/                            Documentation
│   ├── QUICKSTART.md                   5-minute onboarding
│   ├── RESULTS.md                      Complete numerical results
│   └── summary_figure.png              Validation summary (4 panels)
└── requirements.txt                    Pinned dependencies
```

---

## 🚀 Usage Examples

### Run the Synthetic Sweep
```bash
cd phase1
python run_phase1.py
```
Generates `results/phase1_sweep.csv`, `results/phase1_report.md`, figures.

### Schedule Optimal Passes
```bash
# Use your orbit files
python tools/schedule.py \
  --observer /path/to/orbit_files/ \
  --sat S3A \
  --passes 3 8 \
  --pointing-model sky-fixed

# Synthetic observer (quick test)
python tools/schedule.py --passes 3 --out results/my_schedule.md
```

**Output:** Selected pass epochs, predicted separability, timing precision, comparison vs random selection.

### Reproduce Key Results
```bash
# Random pass distribution study
python tools/pass_selection_study.py --observer ../campaign_data --sat S3A --draws 40

# Pointing model comparison
python tools/pointing_model_study.py --observer ../campaign_data --sat S3A

# Track B real-target validation
python tools/track_b.py \
  --observer ../campaign_data --sat S3A \
  --target cryosat-2=L12:/path/to/cryosat2_orbit \
  --target swarm-a=L47:/path/to/swarm_orbit
```

---

## 🔑 Key Findings

### 1️⃣ Pass Selection Dominates Separability
Random draws of 3 passes span **0.08–0.42** (5× range). Optimal selection → **0.001**. This isn't about inclination diversity or velocity—it's about sampling **different target motion directions**.

### 2️⃣ Pointing Model Matters More Than Expected
"Sky-fixed conservative" claim was **wrong**:
- Nadir camera: easier (0.08)
- Target-tracking: **3× harder** (0.60)

### 3️⃣ Stars Help Only for High-Precision Plate Solving
Star-solution prior improves things only when better than **~0.05″**. At typical plate-solve quality (0.1–0.2″), multi-pass geometry already dominates.

### 4️⃣ Real Targets Shift the Distribution
- Synthetic circular orbits: 0.18
- Real satellites (CryoSat-2, Swarm): **0.28**

Pre-registered outcome: **"shifts materially"** ✅

### 5️⃣ Closed-Form Formula Explains the Result
For sky-fixed pointing, separability depends on scatter in apparent target motion:

```
corr = |mean(g)| / sqrt(trace(Cov(g)) + mean(g)²)
```

where `g` = timing Jacobian (angular velocity on sky). Reproduces all test scenarios to **4 decimals**.

---

## 📚 Data Sources

**Observer orbit:** Sentinel-3A precise ephemerides (Copernicus Data Space, 6-day campaign)  
**Real targets:** CryoSat-2, Swarm-A, Swarm-B precise orbits (ESA NSO)  
**Synthetic targets:** Circular LEO orbits (500–900 km, varied inclinations)

Raw orbit products are not included. See [`data/MANIFEST.md`](data/MANIFEST.md) for exact filenames.

---

## ⚠️ Scope & Limitations

**What's included:**
- ✅ Measurement-level Fisher information analysis
- ✅ Multi-pass, multi-target geometry optimization
- ✅ Four pointing-error models tested
- ✅ Real-target validation (3 satellites)
- ✅ Closed-form separability formula

**What's NOT included:**
- ❌ Image rendering, star detection, plate-solving (out of scope)
- ❌ Full Monte Carlo orbit error propagation (quick assessment only)
- ❌ System-level timing promises (Cramér–Rao bound is formal)
- ❌ Physical orbital mechanism explaining motion scatter

**Quote carefully:** These numbers rank geometries and pointing models. They're not system-level performance guarantees.

---

## 🤝 Contributing

Issues and questions welcome! For bugs, include:
- Python version, OS, PARALLAX commit
- Minimal reproducing command
- Error message or unexpected output

See [`.github/ISSUE_TEMPLATE/`](.github/ISSUE_TEMPLATE/) for templates.

---

## 📖 Citation

```bibtex
@software{parallax2026,
  author = {Kulkarni, Vallabh},
  title = {PARALLAX: Separating Clock Error from Pointing Error in Space-Based Satellite Tracking},
  year = {2026},
  url = {https://github.com/VallabhKulkarni-09/PARALLAX},
  version = {0.1.0}
}
```

Or use [`CITATION.cff`](CITATION.cff).

---

## 📄 License

MIT License - see [LICENSE](LICENSE) for details.

---

<div align="center">

**Built with** Python • NumPy • SciPy • Astropy • Matplotlib

Made by [Vallabh Kulkarni](https://github.com/VallabhKulkarni-09)

</div>
