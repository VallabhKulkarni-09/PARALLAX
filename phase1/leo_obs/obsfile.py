"""Plain-text observation format for real (or simulated) calibration data.

One row per frame.  Directions are **astrometric** RA/Dec in degrees, i.e. what
a plate solve against Gaia returns, not model-apparent directions; the reader
converts them with :mod:`leo_obs.astrometry`.  Time tags are UTC as recorded by
the camera, *before* any latency correction.

    # parallax-obs v1
    # tracking: sidereal            (rate | sidereal)
    # tag_convention: start         (start | mid: what the time tag marks)
    # sigma_centroid_arcsec: 0.5
    # sigma_plate_arcsec: 0.1
    # sigma_attitude_arcsec: 5.0
    # truth: latency=0.0125 drift=3e-09 exposure=0.0008   (simulations only)
    frame,pass,target,t_tag_utc,exposure_s,plate_solved,ra0_deg,dec0_deg,ra1_deg,dec1_deg
    0,0,lageos1,2026-10-29T18:03:11.250000,0.5,1,123.4567890,-12.3456789,123.4601234,-12.3401234

``ra0/dec0`` is the streak start (shutter open) and ``ra1/dec1`` the streak
end.  For point-like targets (rate tracking) leave ``ra1/dec1`` empty and put
the mid-exposure position in ``ra0/dec0``.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass, field

import numpy as np
from astropy.time import Time

COLUMNS = ("frame", "pass", "target", "t_tag_utc", "exposure_s", "plate_solved",
           "ra0_deg", "dec0_deg", "ra1_deg", "dec1_deg")
MAGIC = "# parallax-obs v1"


@dataclass
class ObsRow:
    frame: int
    pass_id: int
    target: str
    t_tag_utc: str
    exposure_s: float
    plate_solved: bool
    radec: list[tuple[float, float]]   # 1 (point) or 2 (streak start, end)


@dataclass
class ObsFile:
    meta: dict[str, str]
    rows: list[ObsRow]
    truth: dict[str, float] = field(default_factory=dict)

    def t_tag_gps(self) -> np.ndarray:
        return np.asarray(Time([r.t_tag_utc for r in self.rows], scale="utc", format="isot").gps, dtype=float)


def write_obs(path: str, meta: dict[str, str], rows: list[ObsRow], truth: dict[str, float] | None = None) -> None:
    with open(path, "w", newline="") as fh:
        fh.write(MAGIC + "\n")
        for k, v in meta.items():
            fh.write(f"# {k}: {v}\n")
        if truth:
            fh.write("# truth: " + " ".join(f"{k}={v:.12g}" for k, v in truth.items()) + "\n")
        w = csv.writer(fh)
        w.writerow(COLUMNS)
        for r in rows:
            end = r.radec[1] if len(r.radec) > 1 else ("", "")
            w.writerow([r.frame, r.pass_id, r.target, r.t_tag_utc, f"{r.exposure_s:.6f}", int(r.plate_solved),
                        f"{r.radec[0][0]:.10f}", f"{r.radec[0][1]:.10f}",
                        end[0] if end[0] == "" else f"{end[0]:.10f}",
                        end[1] if end[1] == "" else f"{end[1]:.10f}"])


def read_obs(path: str) -> ObsFile:
    meta: dict[str, str] = {}
    truth: dict[str, float] = {}
    with open(path, newline="") as fh:
        first = fh.readline().strip()
        if first != MAGIC:
            raise ValueError(f"{path}: not a parallax-obs v1 file")
        body = []
        for line in fh:
            if line.startswith("#"):
                key, _, value = line[1:].partition(":")
                key, value = key.strip(), value.strip()
                if key == "truth":
                    for item in value.split():
                        k, v = item.split("=")
                        truth[k] = float(v)
                else:
                    meta[key] = value
            elif line.strip():
                body.append(line)
    reader = csv.DictReader(body)
    if tuple(reader.fieldnames or ()) != COLUMNS:
        raise ValueError(f"{path}: expected columns {COLUMNS}, got {reader.fieldnames}")
    rows = []
    for rec in reader:
        radec = [(float(rec["ra0_deg"]), float(rec["dec0_deg"]))]
        if rec["ra1_deg"].strip():
            radec.append((float(rec["ra1_deg"]), float(rec["dec1_deg"])))
        rows.append(ObsRow(int(rec["frame"]), int(rec["pass"]), rec["target"], rec["t_tag_utc"],
                           float(rec["exposure_s"]), bool(int(rec["plate_solved"])), radec))
    if not rows:
        raise ValueError(f"{path}: no observations")
    return ObsFile(meta, rows, truth)
