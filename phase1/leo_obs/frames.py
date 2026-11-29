"""Time-scale and reference-frame plumbing.

Only two things happen here:

  * GPS-time handling (SP3 epochs are GPS time; astropy does the conversion).
  * ITRS (Earth-fixed) -> GCRS (geocentric celestial) for SP3 positions and
    velocities.

Aberration is deliberately *not* applied by these transforms.  astropy's
ITRS->GCRS is a pure frame rotation; the physical aberration of the observed
line of sight is applied explicitly in ``geometry.py`` so that it is visible and
testable rather than hidden inside a coordinate transform.
"""

from __future__ import annotations

import numpy as np
from astropy import units as u
from astropy.coordinates import (
    GCRS,
    ITRS,
    CartesianDifferential,
    CartesianRepresentation,
    SkyCoord,
)
from astropy.time import Time


def configure_iers(auto_download: bool = False) -> None:
    """Control whether astropy may fetch IERS data.

    Default is offline: the bundled IERS table is used (with a warning if it
    does not cover the epoch).  This keeps runs reproducible and avoids a
    network dependency in the core sweep.  For the real-SP3 credibility pass,
    set ``auto_download=True`` so Earth-orientation parameters are current.
    """
    from astropy.utils import iers

    iers.conf.auto_download = auto_download
    if not auto_download:
        iers.conf.auto_max_age = None


def gps_seconds(t: Time) -> np.ndarray:
    """GPS seconds since the GPS epoch (1980-01-06), as a float array."""
    return np.atleast_1d(t.gps)


def time_from_gps(seconds) -> Time:
    return Time(np.asarray(seconds, dtype=float), format="gps")


# GPS is defined as TAI - 19 s, permanently (neither scale has leap seconds).
GPS_TAI_OFFSET_S = 19.0


def gps_from_isot(label: str) -> float:
    """GPS second count of an SP3-style calendar label.

    SP3 epoch labels are GPS labels.  Interpreting the label as TAI and adding
    19 s recovers the GPS second count exactly; treating it as UTC would be off
    by the current leap-second count.
    """
    return float(Time(label, scale="tai", format="isot").gps) + GPS_TAI_OFFSET_S


def itrs_to_gcrs(
    pos_m: np.ndarray,
    vel_mps: np.ndarray | None,
    t_gps_seconds,
) -> tuple[np.ndarray, np.ndarray | None]:
    """Rotate ECEF position/velocity into GCRS at the given GPS epochs.

    ``pos_m`` has shape (N, 3) in metres; ``t_gps_seconds`` has shape (N,).
    Returns GCRS position (N, 3) in metres and velocity (N, 3) in m/s.
    """
    pos = np.atleast_2d(np.asarray(pos_m, dtype=float))
    n = pos.shape[0]
    t = time_from_gps(t_gps_seconds)
    if t.isscalar:
        t = Time([t.gps] * n, format="gps")

    rep = CartesianRepresentation(pos[:, 0], pos[:, 1], pos[:, 2], unit=u.m)

    if vel_mps is not None:
        vel = np.atleast_2d(np.asarray(vel_mps, dtype=float))
        dif = CartesianDifferential(
            vel[:, 0], vel[:, 1], vel[:, 2], unit=u.m / u.s
        )
        rep = rep.with_differentials(dif)

    sc = SkyCoord(rep, frame=ITRS(obstime=t))
    gcrs = sc.transform_to(GCRS(obstime=t))

    p = gcrs.cartesian.xyz.to_value(u.m).T
    v = None
    if "s" in gcrs.cartesian.differentials:
        v = gcrs.cartesian.differentials["s"].d_xyz.to_value(u.m / u.s).T

    return p, v


def gcrs_to_itrs(
    pos_m: np.ndarray,
    vel_mps: np.ndarray | None,
    t_gps_seconds,
) -> tuple[np.ndarray, np.ndarray | None]:
    """Rotate GCRS position/velocity into ECEF (ITRS).  Inverse of the above.

    Exists so the frame path can be round-trip tested without any SP3 file:
    GCRS -> ITRS -> GCRS must return the input to numerical precision.  A
    one-way transform can be wrong in a way that still looks plausible (the
    orbit just comes out at the wrong altitude or speed), so the round trip is
    the real check.
    """
    pos = np.atleast_2d(np.asarray(pos_m, dtype=float))
    n = pos.shape[0]
    t = time_from_gps(t_gps_seconds)
    if t.isscalar:
        t = Time([t.gps] * n, format="gps")

    rep = CartesianRepresentation(pos[:, 0], pos[:, 1], pos[:, 2], unit=u.m)

    if vel_mps is not None:
        vel = np.atleast_2d(np.asarray(vel_mps, dtype=float))
        dif = CartesianDifferential(
            vel[:, 0], vel[:, 1], vel[:, 2], unit=u.m / u.s
        )
        rep = rep.with_differentials(dif)

    sc = SkyCoord(rep, frame=GCRS(obstime=t))
    itrs = sc.transform_to(ITRS(obstime=t))

    p = itrs.cartesian.xyz.to_value(u.m).T
    v = None
    if "s" in itrs.cartesian.differentials:
        v = itrs.cartesian.differentials["s"].d_xyz.to_value(u.m / u.s).T

    return p, v
