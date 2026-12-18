"""Ephemerides: controlled synthetic orbits and SP3-backed real orbits.

The core model works in GCRS with time measured as float GPS seconds, so that
the sweep is fast and free of frame-transform overhead.  ``Sp3Ephemeris``
converts once at construction and interpolates in GCRS thereafter.
"""

from __future__ import annotations

import gzip
from dataclasses import dataclass, field
from typing import Protocol

import numpy as np

from .constants import DEFAULT_PASS_R_MAX_M, MU_EARTH
from .frames import itrs_to_gcrs
from .sp3 import Sp3Data


@dataclass(frozen=True)
class CoverageReport:
    """Whether an ephemeris can support a requested continuous campaign."""

    complete: bool
    start_covered: bool
    end_covered: bool
    cadence_s: float
    gaps: tuple[tuple[float, float], ...]


def check_coverage(
    data: Sp3Data,
    t0: float,
    t1: float,
    max_gap_s: float | None = None,
) -> CoverageReport:
    """Check endpoint and internal-gap coverage before running Track B.

    The default permitted gap is 1.5 times the record's median cadence.  This
    accepts ordinary file-boundary overlaps while rejecting a missing orbit
    segment that an interpolator would otherwise bridge silently.
    """
    if t1 <= t0:
        raise ValueError("coverage window must have t1 > t0")
    times = np.asarray(data.times, dtype=float)
    if len(times) < 2:
        raise ValueError("at least two ephemeris records are required")
    steps = np.diff(times)
    cadence = float(np.median(steps))
    if cadence <= 0:
        raise ValueError("ephemeris epochs must be strictly increasing")
    allowed = 1.5 * cadence if max_gap_s is None else float(max_gap_s)
    internal = np.where(steps > allowed)[0]
    gaps = tuple(
        (float(times[i]), float(times[i + 1]))
        for i in internal
        if times[i] < t1 and times[i + 1] > t0
    )
    start_covered = bool(times[0] <= t0)
    end_covered = bool(times[-1] >= t1)
    return CoverageReport(
        complete=start_covered and end_covered and not gaps,
        start_covered=start_covered,
        end_covered=end_covered,
        cadence_s=cadence,
        gaps=gaps,
    )


class Ephemeris(Protocol):
    def state(self, t: float) -> tuple[np.ndarray, np.ndarray]:
        """Return GCRS position (m) and velocity (m/s) at GPS seconds ``t``."""


def _rot1(a: float) -> np.ndarray:
    c, s = np.cos(a), np.sin(a)
    return np.array([[1.0, 0.0, 0.0], [0.0, c, -s], [0.0, s, c]])


def _rot3(a: float) -> np.ndarray:
    c, s = np.cos(a), np.sin(a)
    return np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]])


@dataclass
class CircularOrbit:
    """A circular two-body orbit, used for controlled geometry sweeps.

    Deliberately *unperturbed*: the sweep is designed to vary inclination, range
    and relative velocity independently and cleanly.  Real perturbations enter
    only through ``Sp3Ephemeris`` in the credibility pass.
    """

    a: float                  # semi-major axis, m
    inc: float                # inclination, rad
    raan: float               # right ascension of ascending node, rad
    arglat0: float            # argument of latitude at epoch, rad
    epoch: float              # GPS seconds
    mu: float = MU_EARTH

    @property
    def n(self) -> float:
        return float(np.sqrt(self.mu / self.a**3))

    def state(self, t: float) -> tuple[np.ndarray, np.ndarray]:
        u = self.arglat0 + self.n * (t - self.epoch)
        cu, su = np.cos(u), np.sin(u)
        r_pf = np.array([self.a * cu, self.a * su, 0.0])
        v_pf = np.sqrt(self.mu / self.a) * np.array([-su, cu, 0.0])
        R = _rot3(-self.raan) @ _rot1(-self.inc)
        return R @ r_pf, R @ v_pf

    def state_many(self, ts: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        ts = np.atleast_1d(ts)
        u = self.arglat0 + self.n * (ts - self.epoch)
        cu, su = np.cos(u), np.sin(u)
        r_pf = np.stack([self.a * cu, self.a * su, np.zeros_like(u)], axis=-1)
        v_pf = np.sqrt(self.mu / self.a) * np.stack(
            [-su, cu, np.zeros_like(u)], axis=-1
        )
        R = _rot3(-self.raan) @ _rot1(-self.inc)
        return r_pf @ R.T, v_pf @ R.T


class Sp3Ephemeris:
    """Interpolated ephemeris from an SP3 record, expressed in GCRS.

    Uses cubic Hermite interpolation when velocity records are present (cm-level
    for SP3's 30 s sampling) and a natural cubic spline otherwise.
    """

    def __init__(self, data: Sp3Data, to_gcrs: bool = True):
        self.sat_id = data.sat_id
        self.t = np.asarray(data.times, dtype=float)

        if to_gcrs:
            pos, vel = itrs_to_gcrs(data.pos_ecef, data.vel_ecef, self.t)
            self.r = pos
            self.v = vel
        else:
            self.r = np.asarray(data.pos_ecef, dtype=float)
            self.v = None if data.vel_ecef is None else np.asarray(data.vel_ecef)

        self._spline = None
        if self.v is None:
            from scipy.interpolate import CubicSpline

            self._spline = CubicSpline(self.t, self.r, axis=0)

    def state(self, t: float) -> tuple[np.ndarray, np.ndarray]:
        if self._spline is not None:
            r = np.asarray(self._spline(t))
            v = np.asarray(self._spline(t, 1))
            return r, v

        t = float(t)
        if t < self.t[0] or t > self.t[-1]:
            raise ValueError(
                f"epoch {t} outside orbit coverage [{self.t[0]}, {self.t[-1]}]"
            )
        i = int(np.searchsorted(self.t, t, side="right") - 1)
        i = min(max(i, 0), len(self.t) - 2)
        dt = self.t[i + 1] - self.t[i]
        s = (t - self.t[i]) / dt

        h00 = 2 * s**3 - 3 * s**2 + 1
        h10 = s**3 - 2 * s**2 + s
        h01 = -2 * s**3 + 3 * s**2
        h11 = s**3 - s**2

        r = (
            h00 * self.r[i]
            + h10 * dt * self.v[i]
            + h01 * self.r[i + 1]
            + h11 * dt * self.v[i + 1]
        )

        dh00 = 6 * s**2 - 6 * s
        dh10 = 3 * s**2 - 4 * s + 1
        dh01 = -6 * s**2 + 6 * s
        dh11 = 3 * s**2 - 2 * s
        v = (
            dh00 * self.r[i]
            + dh10 * dt * self.v[i]
            + dh01 * self.r[i + 1]
            + dh11 * dt * self.v[i + 1]
        ) / dt
        return r, v

    def state_many(self, ts: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        ts = np.atleast_1d(ts)
        rs, vs = zip(*(self.state(float(t)) for t in ts))
        return np.array(rs), np.array(vs)


class ShiftedEphemeris:
    """A base ephemeris with a constant position offset added.

    Used to inject own-position error: the observation is generated from the
    shifted ephemeris, while the estimator is given the nominal one.
    """

    def __init__(self, base: Ephemeris, offset):
        self.base = base
        self.offset = np.asarray(offset, dtype=float)

    def state(self, t: float) -> tuple[np.ndarray, np.ndarray]:
        r, v = self.base.state(t)
        return r + self.offset, v

    def state_many(self, ts: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        r, v = self.base.state_many(ts)
        return r + self.offset, v


def _concat_records(records: list[Sp3Data], sat_id: str) -> Sp3Data:
    """Merge one satellite's records, sort by epoch, drop duplicates."""
    if not records:
        raise ValueError(f"satellite {sat_id!r} not found in any orbit file")

    all_vel = all(r.vel_ecef is not None for r in records)
    t = np.concatenate([r.times for r in records])
    p = np.concatenate([r.pos_ecef for r in records], axis=0)
    v = np.concatenate([r.vel_ecef for r in records], axis=0) if all_vel else None

    order = np.argsort(t)
    t, p = t[order], p[order]
    if v is not None:
        v = v[order]

    keep = np.concatenate([[True], np.diff(t) > 1e-6])
    return Sp3Data(sat_id, t[keep], p[keep], None if v is None else v[keep])


def read_orbit_text(path) -> str:
    """Read an SP3/EOF file as text, transparently decompressing ``.gz``.

    ESA's Navigation Support Office distributes LEO SP3 files gzipped
    (``261029.cs2.v4.sp3.gz``), while Copernicus Data Space serves EOF
    uncompressed.  Supporting both here keeps the callers format-agnostic.
    """
    if str(path).endswith(".gz"):
        with gzip.open(path, "rt") as fh:
            return fh.read()
    with open(path) as fh:
        return fh.read()


def load_sp3_series(paths, sat_id: str) -> Sp3Data:
    """Concatenate one satellite's records from several SP3 files.

    A single SP3 file covers a day or less, but the geometry sweep needs a
    multi-day series to accumulate several passes.  Files are sorted and
    duplicate epochs dropped.
    """
    from .sp3 import parse_sp3

    records: list[Sp3Data] = []
    for path in paths:
        data = parse_sp3(read_orbit_text(path))
        if sat_id in data:
            records.append(data[sat_id])

    return _concat_records(records, sat_id)


def load_orbit_series(paths, sat_id: str | None = None) -> Sp3Data:
    """Concatenate records from SP3 **or** Sentinel-3 EOF files.

    Format is detected from the first non-whitespace character (``<`` for EOF,
    otherwise SP3), so a campaign directory can mix both.  ``sat_id`` may be
    omitted for EOF files, where it is inferred from the file name.
    """
    from .eof import parse_eof
    from .sp3 import parse_sp3

    records: list[Sp3Data] = []
    for path in paths:
        text = read_orbit_text(path)

        if text.lstrip().startswith("<"):
            records.append(parse_eof(text, sat_id=sat_id))
            continue

        data = parse_sp3(text)
        if sat_id is None:
            if len(data) != 1:
                raise ValueError(
                    f"{path} contains {len(data)} satellites; pass sat_id explicitly"
                )
            records.append(next(iter(data.values())))
        elif sat_id in data:
            records.append(data[sat_id])

    if not records:
        raise ValueError(f"satellite {sat_id!r} not found in any orbit file")
    return _concat_records(records, records[0].sat_id)



def range_between(obs: Ephemeris, tgt: Ephemeris, t: float) -> float:
    ro, _ = obs.state(t)
    rt, _ = tgt.state(t)
    return float(np.linalg.norm(rt - ro))


def find_passes(
    obs: Ephemeris,
    tgt: Ephemeris,
    t0: float,
    t1: float,
    dt: float = 5.0,
    r_max: float = DEFAULT_PASS_R_MAX_M,
    n_passes: int = 3,
    spread: bool = False,
) -> list[tuple[float, float]]:
    """Return up to ``n_passes`` closest approaches with range < ``r_max``.

    Each entry is ``(t_min, range_min)``.  A coarse scan locates local minima of
    range; a bounded scalar minimisation refines each one.

    By default the first ``n_passes`` are returned.  With ``spread=True`` all
    candidates in the window are found and ``n_passes`` are selected evenly
    across them.  For a real multi-day campaign the first few passes are a
    clustered, start-date-dependent sample; spreading avoids letting the
    arbitrary campaign start dominate the geometry.
    """
    from scipy.optimize import minimize_scalar

    ts = np.arange(t0, t1, dt)
    if hasattr(obs, "state_many") and hasattr(tgt, "state_many"):
        ro, _ = obs.state_many(ts)
        rt, _ = tgt.state_many(ts)
        r = np.linalg.norm(rt - ro, axis=1)
    else:
        r = np.array([range_between(obs, tgt, t) for t in ts])

    # The range minimum at closest approach is very sharp (sub-second wide), so
    # the coarse grid only locates a *candidate*; a bounded refinement finds the
    # true minimum.  The coarse filter is loosened by 10% so a true minimum just
    # below r_max is not discarded because the nearest grid sample sits above it.
    idx = (
        np.where(
            (r[1:-1] < r[:-2]) & (r[1:-1] < r[2:]) & (r[1:-1] < r_max * 1.1)
        )[0]
        + 1
    )

    passes: list[tuple[float, float]] = []
    for i in idx:
        lo, hi = ts[i] - dt, ts[i] + dt
        res = minimize_scalar(
            lambda x: range_between(obs, tgt, float(x)),
            bounds=(lo, hi),
            method="bounded",
        )
        if res.fun < r_max:
            passes.append((float(res.x), float(res.fun)))
        if not spread and len(passes) >= n_passes:
            break

    if spread and len(passes) > n_passes:
        pick = np.linspace(0, len(passes) - 1, n_passes).astype(int)
        passes = [passes[i] for i in pick]

    return passes


def rtn_basis(r: np.ndarray, v: np.ndarray) -> np.ndarray:
    """Columns are the radial, along-track and cross-track unit vectors."""
    rh = r / np.linalg.norm(r)
    nh = np.cross(r, v)
    nh = nh / np.linalg.norm(nh)
    th = np.cross(nh, rh)
    return np.column_stack((rh, th, nh))


class RTNOffsetEphemeris:
    """A base ephemeris with a constant offset in the target's own RTN frame.

    This is the target-orbit error model of the calibration work: a precise
    orbit product is wrong by a slowly varying radial/along-track/cross-track
    offset, and over the arcs used here a constant offset is the leading term.
    """

    def __init__(self, base: Ephemeris, rtn_m):
        self.base = base
        self.rtn = np.asarray(rtn_m, dtype=float)

    def state(self, t: float) -> tuple[np.ndarray, np.ndarray]:
        r, v = self.base.state(t)
        return r + rtn_basis(r, v) @ self.rtn, v


def positions_many(eph, ts: np.ndarray) -> np.ndarray:
    """Positions at many epochs, vectorised where the ephemeris allows it.

    ``Sp3Ephemeris.state_many`` loops in Python; visibility sampling over a
    multi-day window needs tens of thousands of epochs, so the cubic Hermite
    formula is evaluated here in vectorised form.  The arithmetic is the same
    as :meth:`Sp3Ephemeris.state`.
    """
    ts = np.atleast_1d(np.asarray(ts, dtype=float))
    if hasattr(eph, "positions_many"):
        return eph.positions_many(ts)
    if isinstance(eph, CircularOrbit):
        return eph.state_many(ts)[0]
    if isinstance(eph, Sp3Ephemeris) and eph._spline is None:
        if ts.min() < eph.t[0] or ts.max() > eph.t[-1]:
            raise ValueError("sample times outside orbit coverage")
        i = np.clip(np.searchsorted(eph.t, ts, side="right") - 1, 0, len(eph.t) - 2)
        dt = (eph.t[i + 1] - eph.t[i])[:, None]
        s = (ts - eph.t[i])[:, None] / dt
        h00 = 2 * s**3 - 3 * s**2 + 1
        h10 = s**3 - 2 * s**2 + s
        h01 = -2 * s**3 + 3 * s**2
        h11 = s**3 - s**2
        return h00 * eph.r[i] + h10 * dt * eph.v[i] + h01 * eph.r[i + 1] + h11 * dt * eph.v[i + 1]
    return np.array([eph.state(float(t))[0] for t in ts])
