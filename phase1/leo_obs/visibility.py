"""Observability mask: can this sensor actually see this target at this time?

Phase 1 accepted any closest approach under 4000 km.  Here an epoch counts
only if every condition below holds:

  * the target is sunlit (cylindrical Earth shadow);
  * the line of sight is at least ``sun_exclusion_deg`` from the Sun;
  * space observer: the line of sight clears the Earth limb plus atmosphere by
    ``limb_clearance_deg``, so the target has a sky (star) background;
  * ground observer: target elevation >= ``min_elevation_deg`` and the Sun is
    below ``max_sun_elevation_deg`` at the site;
  * range <= ``max_range_m`` (a stand-in for limiting magnitude);
  * apparent angular rate <= ``max_rate_deg_s`` (tracking limit).

Not modelled: Moon exclusion, target brightness from size/phase angle, and
star density at the sensor's limiting magnitude.

The Sun direction uses the low-precision Astronomical Almanac series in mean
coordinates of date.  It differs from GCRS by the 0.36° of precession since
J2000, which is irrelevant for a shadow test or a 40° exclusion cone.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .constants import DEG, WGS84_A
from .orbits import positions_many

# JD of the GPS epoch (1980-01-06T00:00 GPS).  GPS and TT differ by 51.184 s,
# which is negligible for a low-precision Sun.
_JD_GPS0 = 2444244.5


def sun_unit(t_gps) -> np.ndarray:
    """Unit vector Earth -> Sun, shape (N, 3)."""
    t = np.atleast_1d(np.asarray(t_gps, dtype=float))
    n = t / 86400.0 + _JD_GPS0 - 2451545.0
    L = np.radians(280.460 + 0.9856474 * n)
    g = np.radians(357.528 + 0.9856003 * n)
    lam = L + np.radians(1.915) * np.sin(g) + np.radians(0.020) * np.sin(2 * g)
    eps = np.radians(23.439 - 4.0e-7 * n)
    s = np.stack(
        [np.cos(lam), np.cos(eps) * np.sin(lam), np.sin(eps) * np.sin(lam)], axis=-1
    )
    return s / np.linalg.norm(s, axis=-1, keepdims=True)


def sunlit(r: np.ndarray, sun: np.ndarray) -> np.ndarray:
    """True where position ``r`` is outside the cylindrical Earth shadow."""
    along = np.sum(r * sun, axis=-1)
    perp = np.linalg.norm(r - along[:, None] * sun, axis=-1)
    return (along > 0) | (perp > WGS84_A)


@dataclass(frozen=True)
class VisibilityMask:
    sun_exclusion_deg: float = 40.0
    require_sunlit: bool = True
    limb_clearance_deg: float = 5.0
    atmosphere_m: float = 100.0e3
    max_range_m: float | None = None
    max_rate_deg_s: float | None = 1.0
    min_elevation_deg: float | None = None      # set => ground observer
    max_sun_elevation_deg: float | None = -12.0  # ground only

    @property
    def ground(self) -> bool:
        return self.min_elevation_deg is not None


def evaluate(observer, target, ts: np.ndarray, mask: VisibilityMask):
    """Return ``(ok, range_m, rate_rad_s)`` at epochs ``ts``."""
    ts = np.atleast_1d(np.asarray(ts, dtype=float))
    r_o = positions_many(observer, ts)
    r_t = positions_many(target, ts)
    los = r_t - r_o
    rng = np.linalg.norm(los, axis=1)
    u = los / rng[:, None]
    sun = sun_unit(ts)
    ok = np.ones(len(ts), dtype=bool)

    if mask.require_sunlit:
        ok &= sunlit(r_t, sun)
    ok &= np.sum(u * sun, axis=1) <= np.cos(mask.sun_exclusion_deg * DEG)

    ro_norm = np.linalg.norm(r_o, axis=1)
    if mask.ground:
        up = r_o / ro_norm[:, None]
        ok &= np.sum(u * up, axis=1) >= np.sin(mask.min_elevation_deg * DEG)
        if mask.max_sun_elevation_deg is not None:
            ok &= np.sum(sun * up, axis=1) <= np.sin(mask.max_sun_elevation_deg * DEG)
    else:
        earth_radius = np.arcsin(np.clip((WGS84_A + mask.atmosphere_m) / ro_norm, -1, 1))
        off_nadir = np.arccos(np.clip(np.sum(u * (-r_o / ro_norm[:, None]), axis=1), -1, 1))
        ok &= off_nadir >= earth_radius + mask.limb_clearance_deg * DEG

    if mask.max_range_m is not None:
        ok &= rng <= mask.max_range_m

    h = 0.5
    lp = positions_many(target, ts + h) - positions_many(observer, ts + h)
    lm = positions_many(target, ts - h) - positions_many(observer, ts - h)
    up_ = lp / np.linalg.norm(lp, axis=1, keepdims=True)
    um_ = lm / np.linalg.norm(lm, axis=1, keepdims=True)
    rate = np.linalg.norm(up_ - um_, axis=1) / (2 * h)
    if mask.max_rate_deg_s is not None:
        ok &= rate <= mask.max_rate_deg_s * DEG
    return ok, rng, rate


def visible_arcs(
    observer,
    target,
    t0: float,
    t1: float,
    arc_s: float,
    mask: VisibilityMask,
    step_s: float = 30.0,
) -> list[tuple[float, float]]:
    """Candidate arcs ``(t_centre, range_at_centre)`` that are fully visible.

    Each contiguous visible window at least ``arc_s`` long yields one arc,
    centred on the minimum range inside the window and clipped so the whole arc
    stays inside it.
    """
    ts = np.arange(t0 + 1.0, t1 - 1.0, step_s)
    ok, rng, _ = evaluate(observer, target, ts, mask)
    arcs: list[tuple[float, float]] = []
    i = 0
    n = len(ts)
    while i < n:
        if not ok[i]:
            i += 1
            continue
        j = i
        while j + 1 < n and ok[j + 1]:
            j += 1
        if ts[j] - ts[i] >= arc_s:
            k = i + int(np.argmin(rng[i : j + 1]))
            centre = float(np.clip(ts[k], ts[i] + arc_s / 2, ts[j] - arc_s / 2))
            arcs.append((centre, float(rng[k])))
        i = j + 1
    return arcs
