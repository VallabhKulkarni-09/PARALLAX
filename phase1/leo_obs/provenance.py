"""Run records for generated results.

Every results file written by the newer tools starts with this header, so a
number can be traced to a code commit, exact input files and parameters.
"""

from __future__ import annotations

import hashlib
import subprocess
from datetime import datetime, timezone
from pathlib import Path


def git_commit() -> str:
    """Return the current commit, suffixed ``+dirty`` if tracked files changed."""
    root = Path(__file__).resolve().parents[2]
    try:
        sha = subprocess.run(
            ["git", "rev-parse", "--short=12", "HEAD"],
            cwd=root, capture_output=True, text=True, check=True,
        ).stdout.strip()
        dirty = subprocess.run(
            ["git", "status", "--porcelain", "--untracked-files=no"],
            cwd=root, capture_output=True, text=True, check=True,
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"
    return sha + ("+dirty" if dirty else "")


def sha256(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def header(tool: str, params: dict, inputs=()) -> list[str]:
    """Markdown lines describing how a results file was produced."""
    lines = [
        "<!-- run record",
        f"tool: {tool}",
        f"commit: {git_commit()}",
        f"generated_utc: {datetime.now(timezone.utc).isoformat(timespec='seconds')}",
    ]
    for key, value in params.items():
        lines.append(f"{key}: {value}")
    for path in inputs:
        lines.append(f"input: {Path(path).name} sha256={sha256(path)}")
    lines += ["-->", ""]
    return lines
