#!/usr/bin/env python3
"""Run the Phase 1 sweep with a real orbit as the observer.

    python tools/run_real_observer.py --sat S3A FILE1 [FILE2 ...]

Accepts SP3 or Sentinel-3 EOF; format is detected from the file content.  For
a multi-day campaign, pass a directory or a shell glob of daily files; they are
concatenated and sorted.  The search window is clipped to the coverage, and the
script warns if that leaves too few passes to fill the multi-pass scenarios.

Note: this uses the real observer ephemeris but *synthetic* target orbits.  It
is the "does the synthetic sweep fool itself?" check on the observer/geometry
side; a fully real run needs real target orbits too.
"""

from __future__ import annotations

import argparse
import glob
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from leo_obs.orbits import Sp3Ephemeris, load_orbit_series  # noqa: E402
from leo_obs.sweep import (  # noqa: E402
    default_scenarios,
    pass_sampling_study,
    real_observer_inclination_study,
    run_sweep,
)


def _expand(patterns: list[str]) -> list[str]:
    files: list[str] = []
    for p in patterns:
        if os.path.isdir(p):
            for pat in ("*.sp3", "*.SP3", "*.sp3.gz", "*.SP3.gz", "*.EOF", "*.eof"):
                files.extend(sorted(glob.glob(os.path.join(p, pat))))
        else:
            files.extend(sorted(glob.glob(p)))
    return files


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--sat", required=True)
    ap.add_argument(
        "--controlled",
        action="store_true",
        help="also run the same-altitude inclination study (isolates inclination)",
    )
    ap.add_argument(
        "--first-passes",
        action="store_true",
        help="use the first N passes instead of spreading them across the window",
    )
    ap.add_argument(
        "--pass-sampling",
        action="store_true",
        help="compare clustered first-N passes with spread passes",
    )
    args = ap.parse_args()
    spread = not args.first_passes

    files = _expand(args.paths)
    if not files:
        print("no orbit files matched")
        return

    data = load_orbit_series(files, args.sat)
    observer = Sp3Ephemeris(data)

    coverage_s = data.times[-1] - data.times[0]
    coverage_days = coverage_s / 86400.0
    margin_s = min(0.05 * 86400.0, 0.1 * coverage_s)
    days = max(0.0, (coverage_s - margin_s) / 86400.0)
    t0 = float(data.times[0])

    if days <= 0.0:
        print("orbit coverage is too short to search for passes")
        return

    print(f"{args.sat}: {len(files)} file(s), {len(data.times)} epochs, "
          f"coverage {coverage_days:.2f} d")
    if coverage_days < 3.0:
        print("WARNING: under 3 days of coverage; multi-pass scenarios will be "
              "sparse or empty. Provide a longer orbit series for the full sweep.\n")

    rows = run_sweep(
        default_scenarios(t0),
        observer=observer,
        t0=t0,
        days=days,
        skip_out_of_coverage=True,
        spread_passes=spread,
    )

    print(f"{'scenario':40s} {'obs':>4s} {'rank':>4s} {'k_scaled':>10s} "
          f"{'max_corr':>9s} {'CRLB_dt_ms':>11s}")
    for r in rows:
        print(f"{r.scenario:40s} {r.n_obs:4d} {r.rank:4d} "
              f"{r.kappa_scaled:10.3g} {r.max_corr:9.4f} {r.crlb_dt_ms:11.4g}")

    if args.controlled:
        print("\nControlled inclination study (all targets at 800 km; "
              "only inclination varies)")
        print(f"{'target inclinations':24s} {'obs':>4s} {'max_corr':>9s}")
        for label, n_obs, corr in real_observer_inclination_study(
            observer, t0, days, spread_passes=spread
        ):
            print(f"{label:24s} {n_obs:4d} {corr:9.4f}")

    if args.pass_sampling:
        print("\nPass-sampling control (same scenarios, only pass selection "
              "changes)")
        print(f"{'scenario':30s} {'first N':>8s} {'spread':>8s} {'obs':>5s}")
        for label, first, spread_corr, n_obs in pass_sampling_study(
            observer, t0, days, skip_out_of_coverage=True
        ):
            print(f"{label:30s} {first:8.4f} {spread_corr:8.4f} {n_obs:5d}")


if __name__ == "__main__":
    main()
