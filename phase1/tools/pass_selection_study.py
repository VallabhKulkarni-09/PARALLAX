#!/usr/bin/env python3
"""How sensitive is multi-pass separability to *which* passes are chosen?

The default sweep takes the first N passes of each target.  Those passes are
clustered at nearly the same relative phase.  This study instead draws N passes
at random from all available passes in the window, repeats the draw many times,
and reports the distribution of `max_corr` for each target set.

Usage (from ``phase1``)::

    ../.venv/bin/python tools/pass_selection_study.py
    ../.venv/bin/python tools/pass_selection_study.py --days 30 --draws 40
"""

from __future__ import annotations

import argparse
import glob
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from leo_obs.provenance import header  # noqa: E402
from leo_obs.constants import (  # noqa: E402
    DEFAULT_PASS_DT_S,
    DEFAULT_PASS_R_MAX_M,
    DEFAULT_TARGET_ALT_KM,
    DEFAULT_TARGET_RAANS_DEG,
    INCLINATION_SETS,
)
from leo_obs.fisher import analyse  # noqa: E402
from leo_obs.model import build_observations, geometric_los, sigma_from_arcsec  # noqa: E402
from leo_obs.orbits import (  # noqa: E402
    Sp3Ephemeris,
    find_passes,
    load_orbit_series,
)
from leo_obs.sweep import OBSERVER, T0, _target  # noqa: E402
from leo_obs.pointing import make_pointing_model  # noqa: E402

SETS = dict(INCLINATION_SETS)


def _passes(observer, target, t0: float, days: float):
    return find_passes(
        observer,
        target,
        t0,
        t0 + days * 86400.0,
        dt=DEFAULT_PASS_DT_S,
        r_max=DEFAULT_PASS_R_MAX_M,
        n_passes=100000,
        spread=True,
    )


def _draw(observer, prepared, n_passes: int, seed: int, sigma: float, pointing_model) -> float:
    rng = np.random.default_rng(seed)
    observations = []
    for tid, target, passes in prepared:
        n = min(n_passes, len(passes))
        idx = rng.choice(len(passes), size=n, replace=False)
        for i in idx:
            t_min, _ = passes[i]
            times = np.linspace(t_min - 30.0, t_min + 30.0, 20)
            observations.extend(
                build_observations(
                    observer, target, times, sigma, target_id=tid, pointing_model=pointing_model
                )
            )
    return analyse(observations).max_timing_pointing_correlation


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=float, default=30.0)
    ap.add_argument("--draws", type=int, default=40)
    ap.add_argument("--passes", type=int, nargs="+", default=[3, 8])
    ap.add_argument("--sigma", type=float, default=0.2)
    ap.add_argument(
        "--pointing-model",
        choices=("sky-fixed", "inertial-rotation", "body-fixed-lvlh", "body-fixed-target-tracking"),
        default="sky-fixed",
        help="mounting-error model; sky-fixed reproduces the published baseline",
    )
    ap.add_argument(
        "--observer",
        nargs="+",
        default=None,
        help="real SP3/EOF files or a directory; default is the synthetic observer",
    )
    ap.add_argument("--sat", default=None, help="satellite id for --observer")
    ap.add_argument(
        "--out",
        default=os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "results",
            "pass_selection_study.md",
        ),
    )
    args = ap.parse_args()

    sigma = sigma_from_arcsec(args.sigma)
    inputs: list[str] = []

    if args.observer:
        files: list[str] = []
        for p in args.observer:
            if os.path.isdir(p):
                for pat in ("*.sp3", "*.SP3", "*.sp3.gz", "*.SP3.gz", "*.EOF", "*.eof"):
                    files.extend(sorted(glob.glob(os.path.join(p, pat))))
            else:
                files.extend(sorted(glob.glob(p)))
        if not files:
            raise SystemExit("no orbit files matched --observer")
        inputs = files
        data = load_orbit_series(files, args.sat)
        observer = Sp3Ephemeris(data)
        coverage_s = float(data.times[-1] - data.times[0])
        margin_s = min(0.05 * 86400.0, 0.1 * coverage_s)
        days = max(0.0, (coverage_s - margin_s) / 86400.0)
        t0 = float(data.times[0])
        observer_desc = (
            f"real {args.sat} ephemeris ({len(files)} file(s), "
            f"{len(data.times)} epochs, {coverage_s / 86400.0:.2f} d coverage)"
        )
        window_desc = (
            f"Search window: the full {days:.2f}-day coverage of the real "
            f"ephemeris ({args.draws} random draws per row)."
        )
    else:
        observer = OBSERVER
        t0, days = T0, args.days
        observer_desc = "synthetic circular, 814 km / 98.65°"
        window_desc = (
            f"Search window: {args.days:g} days. {args.draws} random draws per "
            "row."
        )

    prepared = {
        label: [
            (
                f"t{k}",
                _target(DEFAULT_TARGET_ALT_KM, inc, DEFAULT_TARGET_RAANS_DEG[k], epoch=t0),
                _passes(
                    observer,
                    _target(DEFAULT_TARGET_ALT_KM, inc, DEFAULT_TARGET_RAANS_DEG[k], epoch=t0),
                    t0,
                    days,
                ),
            )
            for k, inc in enumerate(incs)
        ]
        for label, incs in SETS.items()
    }

    empty = [
        f"{label}/{tid}"
        for label, items in prepared.items()
        for tid, _tgt, passes in items
        if not passes
    ]
    if empty:
        raise SystemExit(
            "no passes found for: " + ", ".join(empty)
            + f" (window {days:.2f} d, r_max 4000 km)"
        )

    first_target = prepared[next(iter(prepared))][0][1]
    pointing_model = make_pointing_model(
        args.pointing_model, geometric_los(observer, first_target, t0)
    )

    lines = [
        "# Pass-selection sensitivity",
        "",
        f"Observer: {observer_desc}. Pointing model: `{pointing_model.name}`. "
        "Targets: 800 km, RAANs 40/100/160, only inclination varies.",
        "",
        window_desc,
        "Each draw selects N passes per target from all passes with range "
        "< 4000 km.",
        "",
        "The default sweep uses the *first* N passes, which are clustered at "
        "nearly the same relative phase. This table asks what happens when the "
        "passes are a representative random sample instead.",
        "",
    ]

    for n_passes in args.passes:
        lines.append(f"## N = {n_passes} passes per target")
        lines.append("")
        lines.append(
            "| target inclinations | median | p10 | p90 | min | max |"
        )
        lines.append("|---|---|---|---|---|---|")
        for label in SETS:
            vals = np.array(
                [
                    _draw(observer, prepared[label], n_passes, s, sigma, pointing_model)
                    for s in range(args.draws)
                ]
            )
            lines.append(
                f"| {label} | {np.median(vals):.3f} | "
                f"{np.percentile(vals, 10):.3f} | {np.percentile(vals, 90):.3f} | "
                f"{vals.min():.3f} | {vals.max():.3f} |"
            )
        lines.append("")

    if args.observer:
        reading = [
            "## Reading",
            "",
            "This is the same random-pass test run against the real observer "
            "ephemeris. Compare each median and range with the single spread "
            "selection quoted in the real-observer write-up: if that value sits "
            "inside the spread of draws, it is one sample and must not be read "
            "as a typical or best-case number.",
            "",
        ]
    else:
        reading = [
            "## Reading",
            "",
            "Under random pass selection the inclination sets overlap heavily. At "
            "three passes the medians are all ~0.2 with ranges spanning roughly "
            "0.02-0.7. At eight passes the diverse sets are modestly better "
            "(medians ~0.11) than the all-polar set (~0.18), but the ranges still "
            "overlap. This is nothing like the first-N gap (all-polar ~1.0 versus "
            "diverse 0.15-0.39).",
            "",
            "Conclusion: the first-N result is a sampling artifact. Inclination "
            "diversity may give a weak improvement at high pass counts, but it is "
            "not the first-order driver, and it cannot be relied on as a design "
            "rule.",
            "",
        ]

    if args.pointing_model != "sky-fixed":
        reading = [
            "## Reading",
            "",
            "These values use a non-baseline pointing model and must not be "
            "compared to the published sky-fixed headline without reporting "
            "the model name, attitude law, campaign, and random-draw band.",
            "",
        ]
    lines += reading

    text = "\n".join(lines)
    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    with open(args.out, "w") as fh:
        fh.write(text + "\n")
    print(text)
    print(f"Wrote {args.out}")


if __name__ == "__main__":
    main()
