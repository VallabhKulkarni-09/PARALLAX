#!/usr/bin/env python3
"""Validate an SP3 or Sentinel-3 EOF file and report what the reader recovered.

    python tools/check_sp3.py FILE [--sat G01|S3A]

Format is detected from the content.  Prints satellite count, epoch
count/spacing, velocity availability, and the GCRS conversion/interpolation
check.
"""

from __future__ import annotations

import argparse
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from leo_obs.eof import parse_eof  # noqa: E402
from leo_obs.frames import configure_iers  # noqa: E402
from leo_obs.orbits import Sp3Ephemeris, read_orbit_text  # noqa: E402
from leo_obs.sp3 import parse_sp3  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("path")
    ap.add_argument("--sat", default=None)
    args = ap.parse_args()

    text = read_orbit_text(args.path)

    is_eof = text.lstrip().startswith("<")
    if is_eof:
        d = parse_eof(text, sat_id=args.sat)
        data = {d.sat_id: d}
    else:
        data = parse_sp3(text)

    print(f"file      : {args.path}")
    print(f"format    : {'Sentinel-3 EOF' if is_eof else 'SP3'}")
    print(f"satellites: {len(data)}")
    print(f"ids       : {', '.join(sorted(data)[:12])}{' ...' if len(data) > 12 else ''}")

    sid = args.sat or sorted(data)[0]
    if sid not in data:
        print(f"\nERROR: {sid} not present")
        return

    d = data[sid]
    print(f"\n{sid}: {len(d.times)} epochs, "
          f"spacing {np.median(np.diff(d.times)):.1f} s, "
          f"velocity {'yes' if d.vel_ecef is not None else 'no (spline fallback)'}")
    print(f"  |r| first/last : {np.linalg.norm(d.pos_ecef[0])/1e3:.1f} / "
          f"{np.linalg.norm(d.pos_ecef[-1])/1e3:.1f} km")

    configure_iers(auto_download=True)
    eph = Sp3Ephemeris(d)
    mid = 0.5 * (d.times[0] + d.times[-1])
    r, v = eph.state(mid)
    print(f"  GCRS |r| mid   : {np.linalg.norm(r)/1e3:.1f} km")
    print(f"  GCRS |v| mid   : {np.linalg.norm(v)/1e3:.3f} km/s")
    print("\nOK" if np.isfinite(np.linalg.norm(v)) else "\nWARNING: non-finite velocity")


if __name__ == "__main__":
    main()
