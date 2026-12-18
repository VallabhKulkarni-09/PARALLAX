"""Convert plate-solved (astrometric) directions to the model's apparent LOS.

A plate solve maps the image onto catalogue (Gaia/ICRS) star positions.  Those
positions carry no aberration, so the solve removes the *stars'* aberration,
which is set by the observer's full barycentric velocity ``v_earth + v_obs``.
For an Earth-orbiting target the physically correct apparent direction is
light-time-corrected geometry aberrated by the observer's *geocentric* velocity
only (:func:`leo_obs.model.geometric_los`).  The plate-solved RA/Dec of a
satellite is therefore ~20″ (annual aberration) away from that model
direction.  Comparing the two without this conversion fakes a pointing bias.

The conversion is exact to the second-order v²/c² term (~2 mas):

    apparent = aberrate(astrometric, v_earth_bary + v_obs_gcrs)

Gravitational light bending by the Sun (a few mas away from the Sun) is
ignored.
"""

from __future__ import annotations

import numpy as np
from astropy import units as u
from astropy.coordinates import get_body_barycentric_posvel

from .frames import time_from_gps
from .geometry import aberrate, unit


def earth_barycentric_velocity(t_gps) -> np.ndarray:
    """Earth's BCRS velocity in m/s, shape (N, 3)."""
    t = time_from_gps(np.atleast_1d(np.asarray(t_gps, dtype=float)))
    _, vel = get_body_barycentric_posvel("earth", t)
    return np.atleast_2d(vel.xyz.to_value(u.m / u.s).T)


def radec_to_unit(ra_deg, dec_deg) -> np.ndarray:
    ra = np.radians(np.asarray(ra_deg, dtype=float))
    dec = np.radians(np.asarray(dec_deg, dtype=float))
    return np.stack([np.cos(dec) * np.cos(ra), np.cos(dec) * np.sin(ra), np.sin(dec)], axis=-1)


def unit_to_radec(v: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    v = np.atleast_2d(v)
    v = v / np.linalg.norm(v, axis=1, keepdims=True)
    ra = np.degrees(np.arctan2(v[:, 1], v[:, 0])) % 360.0
    dec = np.degrees(np.arcsin(np.clip(v[:, 2], -1, 1)))
    return ra, dec


def astrometric_to_apparent(s: np.ndarray, v_total: np.ndarray) -> np.ndarray:
    return aberrate(unit(np.asarray(s, dtype=float)), v_total)


def apparent_to_astrometric(a: np.ndarray, v_total: np.ndarray, iters: int = 6) -> np.ndarray:
    """Invert :func:`astrometric_to_apparent` by fixed-point iteration."""
    a = unit(np.asarray(a, dtype=float))
    s = a.copy()
    for _ in range(iters):
        s = unit(s + (a - aberrate(s, v_total)))
    return s
