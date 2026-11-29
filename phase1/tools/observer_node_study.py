#!/usr/bin/env python3
"""Observer-node sensitivity: is the inclination result stable across geometries?

    python tools/observer_node_study.py [--days 10] [--out results/...]

The headline sweep fixes the observer at RAAN 0.  This tool rotates the
observer's node while holding each target set fixed, which exposes how much the
absolute ``max_corr`` depends on the campaign's relative node/phase.  It is the
interaction control that the target-only RAAN study cannot provide.

Writes a markdown table; prints the same table to stdout.
"""

from __future__ import annotations

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from leo_obs.sweep import observer_raan_study  # noqa: E402

RAANS = (0.0, 30.0, 60.0, 90.0, 120.0, 150.0)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=float, default=10.0)
    ap.add_argument("--out", default="results/observer_node_study.md")
    args = ap.parse_args()

    rows = observer_raan_study(raans_deg=RAANS, days=args.days)

    header = (
        "| target set | " + " | ".join(f"node {r:g}°" for r in RAANS)
        + " | median | range |"
    )
    sep = "|---|" + "---|" * 8
    lines = [
        "# Observer-node sensitivity",
        "",
        "Observer: synthetic circular, 814 km / 98.65°. Targets: 800 km, "
        "three per set. Each column is one observer RAAN; the target set is "
        "held fixed. `max_corr` is reported.",
        "",
        f"Search window: {args.days:g} days.",
        "",
        header,
        sep,
    ]
    for label, values, median, lo, hi in rows:
        cells = " | ".join(f"{v:.4f}" for v in values)
        lines.append(f"| {label} | {cells} | {median:.4f} | {lo:.4f}–{hi:.4f} |")

    lines += [
        "",
        "Reading: under first-N pass sampling the synthetic inclination "
        "ordering appears to survive the node sweep — the all-polar set stays "
        "effectively degenerate or marginal at every node, while the sets with "
        "inclination diversity do not — but the absolute value moves by a "
        "factor of a few with the observer's node. A single RAAN-0 run is one "
        "sample, not the worst or typical case.",
        "",
        "Caveat: both the ordering and the level are first-N sampling artifacts. "
        "Under spread pass sampling the ordering disappears even for the "
        "synthetic observer, and a real CryoSat-2 observer is flat at 0.32-0.37 "
        "across all sets. See `real_observer_cryosat2.md` and the pass-sampling "
        "control in `phase1_report.md`. Do not cite the synthetic ordering as "
        "an established design rule.",
    ]

    text = "\n".join(lines) + "\n"
    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    with open(args.out, "w") as fh:
        fh.write(text)
    print(text)


if __name__ == "__main__":
    main()
