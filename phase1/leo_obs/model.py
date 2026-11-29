"""Forward model, residuals, and Jacobian for the joint estimator.

State vector ``x = (dt, da, dd)``:

  * ``dt``  clock/timestamp bias, seconds.  Convention: ``true time =
    recorded time + dt``.
  * ``da``  pointing bias, radians, along local east at the nominal line of
    sight.
  * ``dd``  pointing bias, radians, along local north.

The pointing bias is modelled as constant in the *local tangent frame* over an
arc.  This is the conservative choice for the observability question: a bias
that is fixed in inertial space would be easier to separate from a timing bias.
A per-frame-varying or fully body-fixed bias is a Phase 2 refinement.
"""

from __future__ import annotations

from dataclasses import dataclass, replace

import numpy as np

from .constants import ARCSEC
from .geometry import aberrate, light_time_solve, tangent_basis, unit
from .orbits import Ephemeris


@dataclass
class Observation:
    t: float                       # recorded GPS seconds
    observer: Ephemeris
    target: Ephemeris
    u_obs: np.ndarray              # observed unit line of sight, GCRS
    sigma: float                   # per-axis centroid noise, radians
    e1: np.ndarray                 # local east at nominal LOS
    e2: np.ndarray                 # local north at nominal LOS
    target_id: str = ""


def geometric_los(observer: Ephemeris, target: Ephemeris, t: float) -> np.ndarray:
    """Aberrated, light-time-corrected unit LOS at zero bias."""
    _, r_t, r_o, v_o = light_time_solve(observer, target, t)
    return aberrate(unit(r_t - r_o), v_o)


def predict(obs: Observation, x: np.ndarray) -> np.ndarray:
    """Predicted observed unit LOS for state ``x``."""
    dt, da, dd = (float(v) for v in x)
    t = obs.t + dt

    _, r_t, r_o, v_o = light_time_solve(obs.observer, obs.target, t)
    u = aberrate(unit(r_t - r_o), v_o)
    return unit(u + da * obs.e1 + dd * obs.e2)


def residual(obs: Observation, x: np.ndarray) -> np.ndarray:
    """Two-component residual in the local tangent plane."""
    d = obs.u_obs - predict(obs, x)
    return np.array([float(d @ obs.e1), float(d @ obs.e2)])


def jacobian(
    obs: Observation,
    x: np.ndarray,
    step: tuple[float, float, float] = (1.0e-2, 1.0e-6, 1.0e-6),
) -> np.ndarray:
    """Central-difference Jacobian ``d(residual)/dx``, shape (2, 3).

    Central differences are used because the light-time iteration and the
    aberration transform make a hand-derived analytic Jacobian easy to get
    subtly wrong.  The timing step is 10 ms rather than 1 ms: below ~5 ms the
    O(1) line-of-sight subtraction loses enough significant digits that
    cancellation noise dominates the derivative.
    """
    x = np.asarray(x, dtype=float)
    J = np.zeros((2, 3))
    for k in range(3):
        h = step[k]
        xp = x.copy()
        xm = x.copy()
        xp[k] += h
        xm[k] -= h
        J[:, k] = (residual(obs, xp) - residual(obs, xm)) / (2.0 * h)
    return J


def build_observation(
    observer: Ephemeris,
    target: Ephemeris,
    t: float,
    sigma: float,
    injected: np.ndarray | None = None,
    rng: np.random.Generator | None = None,
    target_id: str = "",
    truth_observer: Ephemeris | None = None,
) -> Observation:
    """Create a synthetic observation with optional injected bias and noise.

    ``truth_observer`` lets the *observed* line of sight be generated from a
    perturbed observer ephemeris while the fitted model uses the nominal one.
    This is how own-position error is injected: the estimator never sees the
    offset, so whatever bias it induces shows up in the recovered parameters.
    """
    u0 = geometric_los(observer, target, t)
    e1, e2 = tangent_basis(u0)

    obs = Observation(
        t=float(t),
        observer=observer,
        target=target,
        u_obs=u0.copy(),
        sigma=float(sigma),
        e1=e1,
        e2=e2,
        target_id=target_id,
    )

    if injected is None:
        injected = np.zeros(3)
    truth = obs if truth_observer is None else replace(obs, observer=truth_observer)
    u = predict(truth, np.asarray(injected, dtype=float))

    if rng is not None and sigma > 0.0:
        n = rng.normal(0.0, sigma, size=2)
        u = unit(u + n[0] * e1 + n[1] * e2)

    obs.u_obs = u
    return obs


def build_observations(
    observer: Ephemeris,
    target: Ephemeris,
    times: np.ndarray,
    sigma: float,
    injected: np.ndarray | None = None,
    rng: np.random.Generator | None = None,
    target_id: str = "",
    truth_observer: Ephemeris | None = None,
) -> list[Observation]:
    return [
        build_observation(
            observer,
            target,
            float(t),
            sigma,
            injected,
            rng,
            target_id,
            truth_observer,
        )
        for t in times
    ]


def sigma_from_arcsec(arcsec: float) -> float:
    return float(arcsec) * ARCSEC
