#!/usr/bin/env python3
"""Run the pre-defined pass-selection study under every pointing model.

This is a thin reproducibility wrapper: it invokes ``pass_selection_study.py``
once per model and writes one Markdown table per model.  Give it the same
``--observer``/``--sat`` inputs used by the real Sentinel-3A campaign.
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path


MODELS = (
    "sky-fixed",
    "inertial-rotation",
    "body-fixed-lvlh",
    "body-fixed-target-tracking",
)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--observer", nargs="+", required=True, help="SP3/EOF files or directory")
    ap.add_argument("--sat", required=True, help="observer satellite id")
    ap.add_argument("--draws", type=int, default=40)
    ap.add_argument("--passes", type=int, nargs="+", default=[3])
    ap.add_argument("--out-dir", default="results/pointing_models")
    args = ap.parse_args()

    script = Path(__file__).with_name("pass_selection_study.py")
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    for model in MODELS:
        out = out_dir / f"pass_selection_{model}.md"
        cmd = [
            sys.executable, str(script), "--observer", *args.observer, "--sat", args.sat,
            "--draws", str(args.draws), "--passes", *(str(p) for p in args.passes),
            "--pointing-model", model, "--out", str(out),
        ]
        print("Running", model)
        subprocess.run(cmd, check=True)


if __name__ == "__main__":
    main()
