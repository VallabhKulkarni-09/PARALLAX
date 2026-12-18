"""Ground-site observers, for validating the calibration on a telescope.

A ground telescope with a GPS-timed camera has the same clock/pointing problem
as a space sensor, and laser ranging gives it a reference orbit.  It is the
cheapest real-data test of the method.

A site is fixed in ITRS, so its ITRS velocity is zero.  It is sampled on a grid,
rotated to GCRS by the same astropy path used for SP3 (which adds the Earth
rotation velocity), and wrapped in the existing cubic Hermite interpolant.  At a
60 s step the interpolation error is micrometres.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from astropy import units as u
from astropy.coordinates import EarthLocation

from .orbits import Sp3Ephemeris
from .sp3 import Sp3Data


@dataclass(frozen=True)
class GroundSite:
    name: str
    lat_deg: float
    lon_deg: float
    height_m: float

    def itrs_m(self) -> np.ndarray:
        loc = EarthLocation.from_geodetic(
            self.lon_deg * u.deg, self.lat_deg * u.deg, self.height_m * u.m
        )
        return np.array([loc.x.to_value(u.m), loc.y.to_value(u.m), loc.z.to_value(u.m)])

    def ephemeris(self, t0: float, t1: float, step_s: float = 60.0) -> Sp3Ephemeris:
        """GCRS ephemeris of the site over ``[t0, t1]`` (GPS seconds)."""
        if t1 <= t0:
            raise ValueError("t1 must be after t0")
        ts = np.arange(t0 - step_s, t1 + 2 * step_s, step_s)
        pos = np.repeat(self.itrs_m()[None, :], len(ts), axis=0)
        vel = np.zeros_like(pos)
        return Sp3Ephemeris(Sp3Data(self.name, ts, pos, vel))


# Approximate public coordinates of ILRS stations; good to ~100 m, which is
# irrelevant for line-of-sight geometry but must not be used for ranging.
SITES = {
    "graz": GroundSite("graz", 47.0671, 15.4934, 493.0),
    "wettzell": GroundSite("wettzell", 49.1444, 12.8780, 665.0),
    "yarragadee": GroundSite("yarragadee", -29.0464, 115.3467, 244.0),
    "herstmonceux": GroundSite("herstmonceux", 50.8674, 0.3361, 76.0),
}


def elevation(r_site: np.ndarray, los: np.ndarray) -> np.ndarray:
    """Elevation (rad) of unit LOS vectors above the geocentric horizon.

    Geocentric rather than geodetic vertical: the two differ by at most 0.19°,
    which is irrelevant for a 20° elevation mask.
    """
    up = r_site / np.linalg.norm(r_site, axis=-1, keepdims=True)
    return np.arcsin(np.clip(np.sum(up * los, axis=-1), -1.0, 1.0))
