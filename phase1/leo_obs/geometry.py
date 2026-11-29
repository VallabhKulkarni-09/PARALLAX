"""Light-time, aberration, and local tangent frames.

All functions operate on GCRS vectors and float GPS seconds.  Sign and
convention notes:

  * The observed direction is the direction *to* the target, i.e. the unit
    vector along ``r_target - r_observer``, with the target evaluated at the
    emission epoch ``t - tau``.
  * Aberration uses the observer's velocity *relative to GCRS*.  The barycentric
    (annual) component is common-mode with the star field and is applied at the
    plate-solve stage; for a differential LEO-to-LEO line of sight the
    geocentric boost is the physically relevant one.
"""

from __future__ import annotations

import numpy as np

from .constants import C_LIGHT
from .orbits import Ephemeris


def unit(v: np.ndarray) -> np.ndarray:
    n = np.linalg.norm(v)
    if n == 0.0:
        raise ValueError("cannot normalise a zero vector")
    return v / n


def light_time_solve(
    observer: Ephemeris,
    target: Ephemeris,
    t_obs: float,
    tol: float = 1e-12,
    max_iter: int = 8,
) -> tuple[float, np.ndarray, np.ndarray, np.ndarray]:
    """Solve ``tau = |r_t(t_obs - tau) - r_o(t_obs)| / c`` by iteration.

    Returns ``(tau, r_target_at_emission, r_observer, v_observer)``.
    """
    r_o, v_o = observer.state(t_obs)
    tau = 0.0
    for _ in range(max_iter):
        r_t, _ = target.state(t_obs - tau)
        tau_new = float(np.linalg.norm(r_t - r_o) / C_LIGHT)
        if abs(tau_new - tau) < tol:
            tau = tau_new
            break
        tau = tau_new
    r_t, _ = target.state(t_obs - tau)
    return tau, r_t, r_o, v_o


def aberrate(u: np.ndarray, v_observer: np.ndarray) -> np.ndarray:
    """Lorentz aberration of direction ``u`` for observer velocity ``v``.

    This is the Lorentz part of SOFA ``eraAb`` (the gravitational-deflection
    term is omitted because a 1,000 km target is not behind the Sun).
    """
    beta = np.asarray(v_observer, dtype=float) / C_LIGHT
    b2 = float(beta @ beta)
    if b2 >= 1.0:
        raise ValueError("observer speed >= c")
    bm1 = np.sqrt(1.0 - b2)
    pdv = float(u @ beta)
    w = 1.0 + pdv / (1.0 + bm1)
    p = bm1 * u + w * beta
    return unit(p)


def tangent_basis(u: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Return local east and north unit vectors orthogonal to ``u``."""
    z = np.array([0.0, 0.0, 1.0])
    e = np.cross(z, u)
    if np.linalg.norm(e) < 1e-9:          # u near a pole: pick another axis
        z = np.array([1.0, 0.0, 0.0])
        e = np.cross(z, u)
    e = unit(e)
    n = unit(np.cross(u, e))
    return e, n
