#!/usr/bin/env python3
"""Synthetic studies that close WS3.1, WS4 and WS6 of the implementation plan.

* ``geometry``: explains the default scenarios with the closed form
  (mean apparent motion versus its scatter).
* ``stars``: adds a star-solution prior on pointing and sweeps its quality.
* ``budget``: per-observation error budget, and how ephemeris and attitude
  errors leak into the fitted clock and pointing terms.

All use the synthetic observer, so they run without data files.
"""

from __future__ import annotations

import argparse
import os
import sys
from dataclasses import replace

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from leo_obs.constants import ARCSEC  # noqa: E402
from leo_obs.estimator import fit  # noqa: E402
from leo_obs.fisher import analyse  # noqa: E402
from leo_obs.model import predict, residual, timing_column  # noqa: E402
from leo_obs.orbits import ShiftedEphemeris  # noqa: E402
from leo_obs.provenance import header  # noqa: E402
from leo_obs.separability import sky_fixed_separability  # noqa: E402
from leo_obs.sweep import OBSERVER, build_scenario, default_scenarios, own_position_sensitivity  # noqa: E402

RESULTS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "results")
PRIORS_ARCSEC = (0.005, 0.01, 0.02, 0.05, 0.1, 0.2, 0.5, 1.0, 2.0, 5.0, 10.0, 20.0, 60.0)


def _write(name: str, lines: list[str]) -> None:
    path = os.path.join(RESULTS, name)
    with open(path, "w") as f:
        f.write("\n".join(lines) + "\n")
    print("wrote", path)


def geometry() -> None:
    lines = header("tools/synthetic_studies.py geometry", {"observer": "synthetic 814 km / 98.65°"})
    lines += [
        "# Why some schedules separate timing from pointing",
        "",
        "`g` is the timing column: the apparent sky motion of the target per "
        "second of clock error, in the per-observation east/north frame. A "
        "constant pointing bias can copy the mean of `g`, never its scatter, so "
        "for each axis `corr = |mean| / sqrt(scatter² + mean²)` with "
        "`scatter² = trace Cov(g)`.",
        "",
        "| scenario | sampling | \\|mean g\\| (″/s) | scatter (″/s) | mean/scatter | predicted | Fisher |",
        "|---|---|---|---|---|---|---|",
    ]
    for spread in (False, True):
        for sc in default_scenarios():
            obs, _ = build_scenario(sc, spread_passes=spread)
            cf = sky_fixed_separability(obs)
            mean = float(np.linalg.norm(cf.mean_timing_column)) / ARCSEC
            scat = float(np.sqrt(np.trace(cf.covariance_timing_column))) / ARCSEC
            full = analyse(obs).max_timing_pointing_correlation
            lines.append(
                f"| {sc.name} | {'spread' if spread else 'first N'} | {mean:.0f} | {scat:.0f} "
                f"| {mean / scat:.2f} | {cf.predicted_max_correlation:.4f} | {full:.4f} |"
            )
    lines += [
        "",
        "## Reading",
        "",
        "Every row is decided by one ratio. Single passes and clustered first-N "
        "passes repeat almost the same sky motion, so the mean dominates the "
        "scatter and the correlation stays near 1. Spreading passes or adding "
        "targets raises the scatter. Inclination, node and relative speed act "
        "only through this scatter, which is why none of them worked as a "
        "standalone rule.",
    ]
    _write("geometry_explanation.md", lines)


def stars() -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    scs = default_scenarios()
    cases = [("1 pass, 300 s arc", scs[2], False), ("3 targets × 3 passes, spread", scs[4], True)]
    lines = header("tools/synthetic_studies.py stars",
                   {"observer": "synthetic 814 km / 98.65°", "sigma_arcsec": 0.2,
                    "priors_arcsec": PRIORS_ARCSEC})
    lines += [
        "# Star-solution prior on pointing",
        "",
        "A plate solve against stars constrains the pointing angles directly. It "
        "enters as a Gaussian prior of σ_prior per axis on the two pointing "
        "parameters. `none` is the published no-star case.",
        "",
        "| σ_prior (″) | " + " | ".join(f"{n}: max_corr | {n}: σ_dt (ms)" for n, _, _ in cases) + " |",
        "|---" * (1 + 2 * len(cases)) + "|",
    ]
    curves = {}
    obs_sets = [build_scenario(sc, spread_passes=sp)[0] for _, sc, sp in cases]
    for prior in (None,) + PRIORS_ARCSEC:
        row = []
        for (name, _, _), obs in zip(cases, obs_sets):
            a = analyse(obs, pointing_prior_sigma=None if prior is None else prior * ARCSEC)
            row += [f"{a.max_timing_pointing_correlation:.4f}", f"{a.crlb_dt_ms:.4f}"]
            if prior is not None:
                curves.setdefault(name, []).append((prior, a.max_timing_pointing_correlation, a.crlb_dt_ms))
        lines.append(f"| {'none' if prior is None else f'{prior:g}'} | " + " | ".join(row) + " |")

    fig, ax = plt.subplots(1, 2, figsize=(10, 4))
    for name, pts in curves.items():
        p = np.array(pts)
        ax[0].semilogx(p[:, 0], p[:, 1], "o-", label=name)
        ax[1].loglog(p[:, 0], p[:, 2], "o-", label=name)
    ax[0].set(xlabel="star prior σ (arcsec)", ylabel="max_corr")
    ax[1].set(xlabel="star prior σ (arcsec)", ylabel="σ_dt (ms)")
    ax[0].legend()
    fig.tight_layout()
    fig.savefig(os.path.join(RESULTS, "star_prior_study.png"), dpi=120)

    lines += [
        "",
        "![star prior](star_prior_study.png)",
        "",
        "## Reading",
        "",
        "A star prior only helps once it is tighter than the pointing "
        "uncertainty the target data already give, which is about "
        "σ_dt × |mean g|: roughly 0.08″ for the single 300 s arc. A typical "
        "plate solve (0.1″ or worse) therefore leaves both the correlation and "
        "σ_dt almost unchanged in this formal model, and multi-pass geometry "
        "is still what separates the terms. Stars matter much more in a real "
        "system, where unmodelled errors inflate the pointing uncertainty well "
        "above this formal floor. The remaining 'pointing' term is whatever "
        "the star solution does not remove: camera-to-attitude-sensor "
        "misalignment when the target frame has too few stars, streaked star "
        "images, or attitude taken from a sensor other than the camera.",
    ]
    _write("star_prior_study.md", lines)


def budget() -> None:
    sc = default_scenarios()[4]
    obs, _ = build_scenario(sc, spread_passes=True)
    rate = np.array([np.linalg.norm(timing_column(o)) for o in obs]) / ARCSEC * 1e-3  # ″/ms
    rng = np.array([np.linalg.norm(o.target.state(o.t)[0] - o.observer.state(o.t)[0]) for o in obs])
    ang = lambda m: m / rng / ARCSEC  # noqa: E731

    def leak(shift_target: bool, d: np.ndarray):
        shifted = []
        for o in obs:
            truth = replace(o, target=ShiftedEphemeris(o.target, d)) if shift_target else \
                replace(o, observer=ShiftedEphemeris(o.observer, d))
            shifted.append(replace(o, u_obs=predict(truth, np.zeros(3))))
        x, _, _ = fit(shifted)
        r = np.concatenate([residual(o, x) for o in shifted])
        return x[0] * 1e3, np.hypot(x[1], x[2]) / ARCSEC, float(np.sqrt(np.mean(r**2))) / ARCSEC

    own = own_position_sensitivity(sc, nominal=_nominal(sc))
    lines = header("tools/synthetic_studies.py budget",
                   {"scenario": sc.name + ", spread", "observer": "synthetic 814 km / 98.65°"})
    lines += [
        "# Error budget for one LEO-to-LEO observation",
        "",
        f"Geometry: {sc.name}, spread passes. Range {rng.min() / 1e3:.0f}–"
        f"{rng.max() / 1e3:.0f} km (median {np.median(rng) / 1e3:.0f} km). "
        f"Apparent target rate {np.median(rate):.2f}″ per ms of clock error "
        f"(median; max {rate.max():.2f}).",
        "",
        "## Line-of-sight error per observation",
        "",
        "| source | size | median error (″) | worst in set (″) |",
        "|---|---|---|---|",
    ]
    for ms in (1, 10, 100):
        lines.append(f"| clock bias | {ms} ms | {ms * np.median(rate):.1f} | {ms * rate.max():.1f} |")
    for m in (1, 10, 100):
        lines.append(f"| target ephemeris, cross-track | {m} m | {np.median(ang(m)):.2f} | {ang(m).max():.2f} |")
    for m in (1, 10):
        lines.append(f"| own position, cross-track | {m} m | {np.median(ang(m)):.2f} | {ang(m).max():.2f} |")
    lines += [
        "| attitude jitter | per frame | equals jitter | equals jitter |",
        "| centroid noise (assumed) | 0.20″ | 0.20 | 0.20 |",
        "| lens distortion | not modelled | — | — |",
        "",
        "## Leakage into the fitted clock and pointing terms",
        "",
        "Truth is generated with the offset; the fit uses the nominal orbits. "
        "No centroid noise is added, so the numbers are deterministic.",
        "",
        "| error injected (5 m) | dt bias (ms) | pointing bias (″) | residual RMS (″) |",
        "|---|---|---|---|",
    ]
    for name, d in (("x", (1, 0, 0)), ("y", (0, 1, 0)), ("z", (0, 0, 1))):
        dt, pt, rms = leak(True, 5.0 * np.array(d, float))
        lines.append(f"| target offset +{name} (all targets) | {dt:.4f} | {pt:.4f} | {rms:.4f} |")
    lines += [
        f"| own position, worst direction | {5 * own.max_timing_ms_per_m:.4f} "
        f"| {5 * own.pointing_singular_arcsec_per_m[0]:.4f} | — |",
        "",
        "Attitude jitter that is random per frame adds to centroid noise. The "
        "timing bound scales with the total noise: 1″ of jitter on top of 0.20″ "
        f"centroid noise raises σ_dt by ×{np.hypot(0.2, 1.0) / 0.2:.1f}.",
        "",
        "## Reading",
        "",
        f"At these ranges a clock bias of about 10 ms already gives "
        f"~{10 * np.median(rate):.0f}″ of error along track, which is the "
        "tens-of-arcseconds scale quoted in the README. Metre-level orbit "
        "error gives sub-arcsecond error. A tens-of-arcsecond discrepancy "
        "therefore points to a clock error of order 10 ms or a pointing error of "
        "the same angular size, which is the pair this project separates. "
        "Orbit error at the 5 m level biases the fitted clock by well under "
        "1 ms.",
    ]
    _write("error_budget.md", lines)


def _nominal(sc):
    from leo_obs.sweep import _nominal_observations

    return _nominal_observations(sc, OBSERVER)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("study", nargs="*", help="geometry, stars, budget (default: all)")
    names = ap.parse_args().study or ["geometry", "stars", "budget"]
    for name in names:
        if name not in ("geometry", "stars", "budget"):
            raise SystemExit(f"unknown study {name!r}")
        globals()[name]()


if __name__ == "__main__":
    main()
