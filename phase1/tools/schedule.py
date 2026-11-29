#!/usr/bin/env python3
"""Choose calibration passes instead of drawing them at random.

Fisher information adds across observations, so each candidate pass is reduced
once to its 3x3 Fisher matrix and any schedule is scored by summing them.  This
works for every pointing model; for the sky-fixed model it is equivalent to the
closed form in ``leo_obs.separability``.  Passes are chosen greedily under a
per-target budget, then refined by single swaps until no swap helps.  The
chosen schedule is re-checked with the full Fisher analysis.

The random baseline uses the same pass lists, arcs and seeds as
``pass_selection_study.py`` so the two tables are directly comparable.
"""

from __future__ import annotations

import argparse
import glob
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from leo_obs.constants import (  # noqa: E402
    DEFAULT_PASS_DT_S,
    DEFAULT_PASS_R_MAX_M,
    DEFAULT_TARGET_ALT_KM,
    DEFAULT_TARGET_RAANS_DEG,
    INCLINATION_SETS,
)
from leo_obs.fisher import analyse, fisher_matrix  # noqa: E402
from leo_obs.model import build_observations, geometric_los, sigma_from_arcsec  # noqa: E402
from leo_obs.orbits import Sp3Ephemeris, find_passes, load_orbit_series  # noqa: E402
from leo_obs.pointing import make_pointing_model  # noqa: E402
from leo_obs.provenance import header  # noqa: E402
from leo_obs.sweep import OBSERVER, T0, _target  # noqa: E402

ARC_S, N_OBS = 60.0, 20


def orbit_files(paths) -> list[str]:
    files: list[str] = []
    for p in paths:
        if os.path.isdir(p):
            for pat in ("*.sp3", "*.SP3", "*.sp3.gz", "*.SP3.gz", "*.EOF", "*.eof"):
                files.extend(sorted(glob.glob(os.path.join(p, pat))))
        else:
            files.extend(sorted(glob.glob(p)))
    return files


def pass_times(t_min: float) -> np.ndarray:
    return np.linspace(t_min - ARC_S / 2.0, t_min + ARC_S / 2.0, N_OBS)


def score(F: np.ndarray, sigma: float = 0.0) -> tuple[float, float]:
    """``(max_corr, sigma_dt)`` from a summed Fisher matrix."""
    try:
        cov = np.linalg.inv(F)
    except np.linalg.LinAlgError:
        return 1.0, float("inf")
    d = np.sqrt(np.abs(np.diag(cov)))
    corr = float(np.max(np.abs(cov[0, 1:]) / (d[0] * d[1:])))
    return min(corr, 1.0), float(d[0])


def candidate_stats(observer, target, passes, sigma, pointing_model) -> np.ndarray:
    return np.array([
        fisher_matrix(build_observations(observer, target, pass_times(t_min), sigma,
                                         pointing_model=pointing_model))[0]
        for t_min, _ in passes
    ])


def optimise(stats: list[np.ndarray], budget: int, sigma: float, objective: int):
    """Greedy selection with swap refinement. Returns per-target index lists."""
    chosen: list[list[int]] = [[] for _ in stats]

    def total(sel):
        s = np.zeros((3, 3))
        for k, idx in enumerate(sel):
            if idx:
                s += stats[k][idx].sum(axis=0)
        return score(s, sigma)[objective] if np.trace(s) > 0 else np.inf

    for _ in range(sum(min(budget, len(s)) for s in stats)):
        best = None
        for k, s in enumerate(stats):
            if len(chosen[k]) >= min(budget, len(s)):
                continue
            for i in range(len(s)):
                if i in chosen[k]:
                    continue
                trial = [list(c) for c in chosen]
                trial[k].append(i)
                v = total(trial)
                if best is None or v < best[0]:
                    best = (v, k, i)
        chosen[best[1]].append(best[2])

    current = total(chosen)
    for _ in range(50):
        improved = False
        for k, s in enumerate(stats):
            for pos in range(len(chosen[k])):
                for i in range(len(s)):
                    if i in chosen[k]:
                        continue
                    trial = [list(c) for c in chosen]
                    trial[k][pos] = i
                    v = total(trial)
                    if v < current - 1e-12:
                        chosen, current, improved = trial, v, True
        if not improved:
            break
    return chosen


def random_draw(stats: list[np.ndarray], budget: int, seed: int) -> np.ndarray:
    """Same RNG sequence as ``pass_selection_study._draw``."""
    rng = np.random.default_rng(seed)
    s = np.zeros((3, 3))
    for st in stats:
        idx = rng.choice(len(st), size=min(budget, len(st)), replace=False)
        s += st[idx].sum(axis=0)
    return s


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--observer", nargs="+", default=None, help="SP3/EOF files or directory")
    ap.add_argument("--sat", default=None)
    ap.add_argument("--days", type=float, default=30.0, help="synthetic observer window")
    ap.add_argument("--passes", type=int, nargs="+", default=[3, 8])
    ap.add_argument("--draws", type=int, default=40)
    ap.add_argument("--sigma", type=float, default=0.2, help="centroid noise, arcsec")
    ap.add_argument("--objective", choices=("corr", "sigma_dt"), default="corr")
    ap.add_argument("--pointing-model", default="sky-fixed",
                    choices=("sky-fixed", "inertial-rotation", "body-fixed-lvlh",
                             "body-fixed-target-tracking"))
    ap.add_argument("--out", default="results/schedule_study.md")
    args = ap.parse_args()

    sigma = sigma_from_arcsec(args.sigma)
    inputs: list[str] = []
    if args.observer:
        inputs = orbit_files(args.observer)
        if not inputs:
            raise SystemExit("no orbit files matched --observer")
        data = load_orbit_series(inputs, args.sat)
        observer = Sp3Ephemeris(data)
        span = float(data.times[-1] - data.times[0])
        days = (span - min(0.05 * 86400.0, 0.1 * span)) / 86400.0
        t0 = float(data.times[0])
        desc = f"real {args.sat}, {len(inputs)} file(s), {span / 86400:.2f} d"
    else:
        observer, t0, days = OBSERVER, T0, args.days
        desc = "synthetic circular, 814 km / 98.65°"
    objective = 0 if args.objective == "corr" else 1

    lines = header(
        "tools/schedule.py",
        {"observer": desc, "window_days": f"{days:.3f}", "passes": args.passes,
         "draws": args.draws, "seeds": f"0..{args.draws - 1}", "sigma_arcsec": args.sigma,
         "objective": args.objective, "pointing_model": args.pointing_model, "arc": f"{ARC_S:g} s, {N_OBS} obs"},
        inputs,
    )
    lines += [
        "# Optimised versus random pass schedules",
        "",
        f"Observer: {desc}. Targets: {DEFAULT_TARGET_ALT_KM:g} km, RAANs "
        "40/100/160, inclination varies. "
        f"Pointing model: `{args.pointing_model}`. "
        f"Objective: minimise `{args.objective}`.",
        "",
        "Random columns use the same pass lists and seeds as "
        "`pass_selection_study.py`. `opt (sum)` is the scheduler's own score from summed per-pass Fisher matrices; "
        "`opt (Fisher)` re-checks it with the full analysis. `pct` is the "
        "percentage of random draws that are worse than the optimised schedule.",
        "",
    ]
    for budget in args.passes:
        lines += [
            f"## N = {budget} passes per target",
            "",
            "| target inclinations | random median | p10 | p90 | opt (sum) | opt (Fisher) "
            "| pct | σ_dt random median (µs) | σ_dt opt (µs) |",
            "|---|---|---|---|---|---|---|---|---|",
        ]
        schedules = []
        for label, incs in INCLINATION_SETS:
            targets = [
                _target(DEFAULT_TARGET_ALT_KM, inc, DEFAULT_TARGET_RAANS_DEG[k], epoch=t0)
                for k, inc in enumerate(incs)
            ]
            passes = [
                find_passes(observer, tgt, t0, t0 + days * 86400.0, dt=DEFAULT_PASS_DT_S,
                            r_max=DEFAULT_PASS_R_MAX_M, n_passes=100000, spread=True)
                for tgt in targets
            ]
            model = make_pointing_model(args.pointing_model, geometric_los(observer, targets[0], t0))
            stats = [candidate_stats(observer, tgt, p, sigma, model)
                     for tgt, p in zip(targets, passes)]
            rand = np.array([score(random_draw(stats, budget, s), sigma) for s in range(args.draws)])
            chosen = optimise(stats, budget, sigma, objective)
            opt = score(sum(stats[k][idx].sum(axis=0) for k, idx in enumerate(chosen)), sigma)
            obs = []
            for k, idx in enumerate(chosen):
                for i in idx:
                    obs += build_observations(observer, targets[k], pass_times(passes[k][i][0]),
                                              sigma, target_id=f"t{k}", pointing_model=model)
            full = analyse(obs)
            pct = 100.0 * float(np.mean(rand[:, objective] > opt[objective]))
            lines.append(
                f"| {label} | {np.median(rand[:, 0]):.3f} | {np.percentile(rand[:, 0], 10):.3f} "
                f"| {np.percentile(rand[:, 0], 90):.3f} | {opt[0]:.3f} "
                f"| {full.max_timing_pointing_correlation:.3f} | {pct:.0f} "
                f"| {np.median(rand[:, 1]) * 1e6:.1f} | {opt[1] * 1e6:.1f} |"
            )
            hours = ", ".join(
                f"t{k}:" + "/".join(f"{(passes[k][i][0] - t0) / 3600:.1f}" for i in sorted(idx))
                for k, idx in enumerate(chosen)
            )
            schedules.append(f"- {label}: {hours}")
            print(label, budget, f"{opt[0]:.4f}", f"{full.max_timing_pointing_correlation:.4f}",
                  flush=True)
        lines += ["", "Chosen pass epochs (hours after window start, per target):", ""]
        lines += schedules + [""]
    lines += [
        "## Reading",
        "",
        "The optimised value is a property of exact orbits. In a real campaign "
        "the chosen passes still carry orbit, attitude and distortion error, so "
        "treat the gap to the random median as the scheduling headroom, not as "
        "a guaranteed accuracy.",
        "",
    ]
    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    with open(args.out, "w") as f:
        f.write("\n".join(lines))
    print("wrote", args.out)


if __name__ == "__main__":
    main()
