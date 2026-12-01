# Quick Start Guide

Get PARALLAX running in 5 minutes.

## 1. Install

```bash
git clone https://github.com/VallabhKulkarni-09/PARALLAX.git
cd PARALLAX
python3 -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

**Requirements:** Python 3.12+

## 2. Run tests

```bash
cd phase1
python -m pytest tests -q
```

You should see `50 passed in ~20s`.

## 3. Generate the synthetic baseline

```bash
python run_phase1.py
```

This writes:
- `results/phase1_sweep.csv` — machine-readable table
- `results/phase1_report.md` — formatted report
- `results/phase1_figures.png` — four-panel plot

**What it does:** Sweeps target geometry (inclination, RAAN, altitude, arc length, pass count) and reports `max_corr`, timing precision, and condition numbers.

## 4. Try the scheduler

```bash
# Synthetic observer, 3 passes per target
python tools/schedule.py --passes 3

# Check the output
cat results/schedule_study.md
```

You'll see a table comparing:
- Random selection: median ~0.2
- Optimized selection: ~0.001–0.01

The scheduler picks passes that maximize the scatter in the target's apparent sky motion.

## 5. (Optional) Run with real orbits

If you have Sentinel-3 EOF files or SP3 orbit products:

```bash
# Sentinel-3A example
python tools/schedule.py \
  --observer /path/to/S3A_*.EOF \
  --sat S3A \
  --passes 3 8 \
  --out results/my_schedule.md
```

The tool auto-detects the format (EOF vs SP3) and loads the observer's real trajectory.

## What next?

- **Understand the result:** Read `phase1/README.md` for the technical details
- **Run more studies:** See `phase1/tools/` for the other drivers
- **Check reproducibility:** `phase1_sweep.csv` regenerates byte-identical (CI drift check)

## Troubleshooting

**Import errors:**
```bash
pip install -e .  # Editable install
```

**Tests fail:**
Check Python version (`python --version`). 3.12+ required.

**Slow tests:**
The Fisher analysis is exact (no approximations), so some scenarios take 10–20s. Normal.
