"""Minimal SP3-c/d reader.

Written in-house rather than pulled from a library because two behaviours must
be exact and are easy to get silently wrong:

  * SP3 writes ``0.000000`` for an absent record.  A real ECEF position is never
    exactly the origin, so an all-zero triple is treated as *missing*, not as a
    valid point at the geocentre.
  * Velocity records (``V``) live on separate lines from position records
    (``P``) and are not guaranteed to be present for every epoch.  They are
    matched by (satellite, epoch); if any epoch lacks a velocity record the
    whole satellite falls back to position-only interpolation.

Units: SP3 positions are km and velocities dm/s.  Everything returned here is
SI (m, m/s), ECEF (ITRS).
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .frames import gps_from_isot


@dataclass
class Sp3Data:
    """One satellite's SP3 record, sorted by epoch."""

    sat_id: str
    times: np.ndarray            # float GPS seconds, shape (N,)
    pos_ecef: np.ndarray         # (N, 3) metres, ITRS
    vel_ecef: np.ndarray | None  # (N, 3) m/s, ITRS, or None

    def __post_init__(self) -> None:
        order = np.argsort(self.times)
        self.times = np.asarray(self.times, dtype=float)[order]
        self.pos_ecef = np.asarray(self.pos_ecef, dtype=float)[order]
        if self.vel_ecef is not None:
            self.vel_ecef = np.asarray(self.vel_ecef, dtype=float)[order]


def _flo(field: str) -> float:
    return float(field)


def _is_missing(x: float, y: float, z: float) -> bool:
    return x == 0.0 and y == 0.0 and z == 0.0


def _parse_epoch(line: str) -> float:
    """Parse an SP3 ``*`` epoch line into GPS seconds."""
    f = line[1:].split()
    if len(f) < 6:
        raise ValueError(f"malformed SP3 epoch line: {line!r}")
    year, month, day, hour, minute = (int(v) for v in f[:5])
    second = float(f[5])
    return gps_from_isot(
        f"{year:04d}-{month:02d}-{day:02d}T{hour:02d}:{minute:02d}:{second:011.8f}"
    )


def parse_sp3(text: str) -> dict[str, Sp3Data]:
    """Parse SP3-c/d text into ``{sat_id: Sp3Data}`` (SI units, ECEF)."""
    pos_map: dict[str, dict[float, tuple[float, float, float]]] = {}
    vel_map: dict[str, dict[float, tuple[float, float, float]]] = {}

    current_epoch: float | None = None

    for raw in text.splitlines():
        line = raw.rstrip("\r\n")
        if not line:
            continue

        if line.startswith("*"):
            current_epoch = _parse_epoch(line)
            continue

        if current_epoch is None:
            continue

        if line.startswith("P"):
            sid = line[1:4].strip()
            x, y, z = (_flo(line[4:18]), _flo(line[18:32]), _flo(line[32:46]))
            if _is_missing(x, y, z):
                continue
            pos_map.setdefault(sid, {})[current_epoch] = (
                x * 1.0e3,
                y * 1.0e3,
                z * 1.0e3,
            )
        elif line.startswith("V"):
            sid = line[1:4].strip()
            vx, vy, vz = (_flo(line[4:18]), _flo(line[18:32]), _flo(line[32:46]))
            if _is_missing(vx, vy, vz):
                continue
            vel_map.setdefault(sid, {})[current_epoch] = (
                vx * 0.1,
                vy * 0.1,
                vz * 0.1,
            )

    out: dict[str, Sp3Data] = {}
    for sid, records in pos_map.items():
        epochs = np.array(sorted(records), dtype=float)
        pos = np.array([records[t] for t in epochs], dtype=float)

        vel = None
        vrec = vel_map.get(sid)
        if vrec is not None and all(t in vrec for t in epochs):
            vel = np.array([vrec[t] for t in epochs], dtype=float)

        out[sid] = Sp3Data(sid, epochs, pos, vel)

    return out
