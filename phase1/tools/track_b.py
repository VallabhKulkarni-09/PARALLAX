#!/usr/bin/env python3
"""Track B: real-target validation, exactly as pre-registered.

See ``track_b_preregistration.md`` (tag ``track-b-prereg``).  The candidate
list, its order, the coverage rule, pass parameters, noise, draw count, seeds
and decision rule are fixed here and are not command-line options.

Every candidate must be either supplied or declared unavailable, so a missing
satellite is recorded in the report instead of silently skipped::

    python tools/track_b.py --observer ../campaign_data --sat S3A \\
        --target sentinel-3b=S3B:../track_b_data/s3b \\
        --target cryosat-2=L12:../track_b_data/cs2 \\
        --unavailable "sentinel-6a=no account for the product source" ...
"""

from __future__ import annotations

import argparse
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from leo_obs.constants import DEFAULT_PASS_DT_S, DEFAULT_PASS_R_MAX_M  # noqa: E402
from leo_obs.fisher import analyse  # noqa: E402
from leo_obs.model import build_observations, sigma_from_arcsec  # noqa: E402
from leo_obs.orbits import Sp3Ephemeris, check_coverage, find_passes, load_orbit_series  # noqa: E402
from leo_obs.provenance import header  # noqa: E402
from schedule import orbit_files, pass_times  # noqa: E402

CANDIDATES = ("sentinel-3b", "sentinel-6a", "cryosat-2", "jason-3", "swarm-a", "swarm-b")
MAX_TARGETS, MIN_TARGETS = 4, 2
DRAWS, PASSES, SIGMA_ARCSEC = 40, 3, 0.20
M_SYN, BAND, TOL = 0.18, (0.08, 0.42), 0.05


def decide(m_real: float) -> tuple[str, list[str]]:
    """Apply the pre-registered rule. Returns (outcome, conditions that hold)."""
    delta = abs(m_real - M_SYN)
    outside = max(BAND[0] - m_real, m_real - BAND[1], 0.0)
    held = []
    if BAND[0] <= m_real <= BAND[1] and delta <= TOL:
        held.append("survives")
    if delta > TOL and m_real < 0.5:
        held.append("shifts materially")
    if m_real >= 0.5 or outside > TOL:
        held.append("artefact")
    # The rule does not rank overlapping rows; the most severe one is applied.
    for outcome in ("artefact", "shifts materially", "survives"):
        if outcome in held:
            return outcome, held
    raise AssertionError("decision rule left a gap")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--observer", nargs="+", required=True)
    ap.add_argument("--sat", required=True)
    ap.add_argument("--target", action="append", default=[], help="name=SATID:path")
    ap.add_argument("--unavailable", action="append", default=[], help="name=reason")
    ap.add_argument("--out", default="results/track_b.md")
    args = ap.parse_args()

    supplied = {}
    for spec in args.target:
        name, rest = spec.split("=", 1)
        sat, path = rest.split(":", 1)
        supplied[name] = (sat, path)
    unavailable = dict(s.split("=", 1) for s in args.unavailable)
    unknown = (set(supplied) | set(unavailable)) - set(CANDIDATES)
    missing = set(CANDIDATES) - set(supplied) - set(unavailable)
    if unknown or missing:
        raise SystemExit(f"unknown: {sorted(unknown)}; undeclared candidates: {sorted(missing)}")

    obs_files = orbit_files(args.observer)
    data = load_orbit_series(obs_files, args.sat)
    observer = Sp3Ephemeris(data)
    span = float(data.times[-1] - data.times[0])
    days = (span - min(0.05 * 86400.0, 0.1 * span)) / 86400.0
    t0 = float(data.times[0])
    t1 = t0 + days * 86400.0

    # Selection happens before any correlation is computed.
    chosen, log, inputs = [], [], list(obs_files)
    for name in CANDIDATES:
        if len(chosen) == MAX_TARGETS:
            log.append(f"| {name} | not needed (4 already chosen) |")
            continue
        if name in unavailable:
            log.append(f"| {name} | unavailable: {unavailable[name]} |")
            continue
        sat, path = supplied[name]
        files = orbit_files([path])
        tdata = load_orbit_series(files, sat)
        cov = check_coverage(tdata, t0 - 60.0, t1 + 60.0)
        if not cov.complete:
            log.append(f"| {name} | dropped: start={cov.start_covered} end={cov.end_covered} "
                       f"gaps={len(cov.gaps)} |")
            continue
        chosen.append((name, Sp3Ephemeris(tdata)))
        inputs += files
        log.append(f"| {name} | selected ({len(tdata.times)} epochs, {cov.cadence_s:g} s) |")

    lines = header("tools/track_b.py",
                   {"observer": f"{args.sat}, {days:.2f} d", "draws": DRAWS, "passes": PASSES,
                    "sigma_arcsec": SIGMA_ARCSEC, "pass_dt_s": DEFAULT_PASS_DT_S,
                    "r_max_m": DEFAULT_PASS_R_MAX_M, "seeds": f"0..{DRAWS - 1}"}, inputs)
    lines += ["# Track B: real-target validation", "",
              "Run under the rule in `track_b_preregistration.md` (tag `track-b-prereg`).", "",
              "## Target selection", "", "| candidate | status |", "|---|---|", *log, ""]

    if len(chosen) < MIN_TARGETS:
        lines += [f"Only {len(chosen)} target(s) have full coverage. As pre-registered, "
                  "Track B cannot run and no synthetic substitute is used."]
    else:
        sigma = sigma_from_arcsec(SIGMA_ARCSEC)
        prepared = []
        for name, tgt in chosen:
            passes = find_passes(observer, tgt, t0, t1, dt=DEFAULT_PASS_DT_S,
                                 r_max=DEFAULT_PASS_R_MAX_M, n_passes=100000, spread=True)
            if not passes:
                raise SystemExit(f"{name}: no passes in window")
            prepared.append((name, tgt, passes))
        overall, per_target = [], {n: [] for n, _, _ in prepared}
        for seed in range(DRAWS):
            rng = np.random.default_rng(seed)
            obs_all = []
            for name, tgt, passes in prepared:
                idx = rng.choice(len(passes), size=min(PASSES, len(passes)), replace=False)
                obs = []
                for i in idx:
                    obs += build_observations(observer, tgt, pass_times(passes[i][0]), sigma,
                                              target_id=name)
                per_target[name].append(analyse(obs).max_timing_pointing_correlation)
                obs_all += obs
            overall.append(analyse(obs_all).max_timing_pointing_correlation)
        overall = np.array(overall)
        m_real = float(np.median(overall))
        outcome, held = decide(m_real)
        lines += [
            "## Result", "",
            f"`M_real` = **{m_real:.3f}** (p10 {np.percentile(overall, 10):.3f}, "
            f"p90 {np.percentile(overall, 90):.3f}) against `M_syn` = {M_SYN} "
            f"and band {BAND}.", "",
            f"Outcome: **{outcome}**. Conditions that hold: {', '.join(held)}.", "",
            "| target | passes available | single-target median max_corr |", "|---|---|---|",
            *[f"| {n} | {len(p)} | {np.median(per_target[n]):.3f} |" for n, _, p in prepared], "",
        ]
    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    with open(args.out, "w") as f:
        f.write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
