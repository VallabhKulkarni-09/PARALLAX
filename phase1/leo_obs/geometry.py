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


def aberration_derivative(
    u: np.ndarray,
    du_dt: np.ndarray,
    v_observer: np.ndarray,
    dv_observer_dt: np.ndarray,
) -> np.ndarray:
    """Time derivative of :func:`aberrate`.

    This is the derivative of the same Lorentz transform used by ``aberrate``.
    Keeping it beside the forward transform makes the timing Jacobian explicit
    and leaves central differencing available as an independent test oracle.
    """
    beta = np.asarray(v_observer, dtype=float) / C_LIGHT
    dbeta = np.asarray(dv_observer_dt, dtype=float) / C_LIGHT
    b2 = float(beta @ beta)
    s = np.sqrt(1.0 - b2)
    q = 1.0 + s
    ub = float(u @ beta)
    ds = -float(beta @ dbeta) / s
    dw = (float(du_dt @ beta) + float(u @ dbeta)) / q - ub * ds / q**2
    w = 1.0 + ub / q
    p = s * u + w * beta
    dp = ds * u + s * du_dt + dw * beta + w * dbeta
    p_hat = unit(p)
    return (np.eye(3) - np.outer(p_hat, p_hat)) @ dp / np.linalg.norm(p)


def stable_tangent_reference(u: np.ndarray) -> np.ndarray:
    """Choose a Cartesian reference least aligned with ``u``.

    A campaign stores this vector once and supplies it to ``tangent_basis`` for
    every observation.  That avoids redefining a constant pointing offset when
    the line of sight crosses the GCRS pole.
    """
    axes = np.eye(3)
    return axes[int(np.argmin(np.abs(axes @ unit(u))))]


def tangent_basis(
    u: np.ndarray, reference: np.ndarray | None = None
) -> tuple[np.ndarray, np.ndarray]:
    """Return a tangent basis, optionally transported from a fixed reference.

    Without ``reference`` this preserves the historical east/north convention.
    With it, the projected reference defines the first axis continuously over
    an arc, including a GCRS-pole crossing.
    """
    if reference is None:
        reference = np.array([0.0, 0.0, 1.0])
        if np.linalg.norm(np.cross(reference, u)) < 1e-9:
            reference = np.array([1.0, 0.0, 0.0])
    e = np.cross(reference, u)
    if np.linalg.norm(e) < 1e-12:
        raise ValueError("tangent reference is parallel to line of sight")
    e = unit(e)
    n = unit(np.cross(u, e))
    return e, n
