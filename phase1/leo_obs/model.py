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
from .geometry import (
    aberrate,
    aberration_derivative,
    light_time_solve,
    tangent_basis,
    unit,
)
from .orbits import Ephemeris
from .pointing import PointingModel, SkyFixed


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
    pointing_model: PointingModel = SkyFixed()


def geometric_los(observer: Ephemeris, target: Ephemeris, t: float) -> np.ndarray:
    """Aberrated, light-time-corrected unit LOS at zero bias."""
    _, r_t, r_o, v_o = light_time_solve(observer, target, t)
    return aberrate(unit(r_t - r_o), v_o)


def timing_column(obs: Observation, acceleration_step: float = 0.1) -> np.ndarray:
    """Analytic ``d(residual)/d(dt)`` at zero bias.

    The retarded target velocity is differentiated through the light-time
    equation.  The observer acceleration needed by the aberration derivative
    is estimated from its velocity only; ``Ephemeris`` deliberately exposes no
    acceleration contract.  This is still distinct from differencing the LOS
    and is checked against the latter in tests.
    """
    tau, r_t, r_o, v_o = light_time_solve(obs.observer, obs.target, obs.t)
    r = r_t - r_o
    distance = float(np.linalg.norm(r))
    u = r / distance
    v_t = obs.target.state(obs.t - tau)[1]
    # tau' = u.(v_t-v_o)/c / (1 + u.v_t/c)
    tau_dot = float(u @ (v_t - v_o)) / (299792458.0 + float(u @ v_t))
    dr_dt = v_t * (1.0 - tau_dot) - v_o
    du_dt = (np.eye(3) - np.outer(u, u)) @ dr_dt / distance
    h = float(acceleration_step)
    v_plus = obs.observer.state(obs.t + h)[1]
    v_minus = obs.observer.state(obs.t - h)[1]
    a_o = (v_plus - v_minus) / (2.0 * h)
    du_ab_dt = aberration_derivative(u, du_dt, v_o, a_o)
    # residual is observed minus predicted.
    return -np.array([float(du_ab_dt @ obs.e1), float(du_ab_dt @ obs.e2)])


def predict(obs: Observation, x: np.ndarray) -> np.ndarray:
    """Predicted observed unit LOS for state ``x``."""
    dt, da, dd = (float(v) for v in x)
    t = obs.t + dt

    _, r_t, r_o, v_o = light_time_solve(obs.observer, obs.target, t)
    u = aberrate(unit(r_t - r_o), v_o)
    return unit(u + obs.pointing_model.displacement(obs, t, u, np.array([da, dd])))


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
    # The pointing columns are exact only for the historical sky-fixed model.
    J[:, 0] = timing_column(obs)
    for k in range(1, 3):
        h = step[k]
        xp = x.copy()
        xm = x.copy()
        xp[k] += h
        xm[k] -= h
        J[:, k] = (residual(obs, xp) - residual(obs, xm)) / (2.0 * h)
    return J


def numerical_jacobian(
    obs: Observation,
    x: np.ndarray,
    step: tuple[float, float, float] = (1.0e-2, 1.0e-6, 1.0e-6),
) -> np.ndarray:
    """Central-difference Jacobian retained as a test oracle."""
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
    basis_reference: np.ndarray | None = None,
    pointing_model: PointingModel | None = None,
) -> Observation:
    """Create a synthetic observation with optional injected bias and noise.

    ``truth_observer`` lets the *observed* line of sight be generated from a
    perturbed observer ephemeris while the fitted model uses the nominal one.
    This is how own-position error is injected: the estimator never sees the
    offset, so whatever bias it induces shows up in the recovered parameters.
    """
    u0 = geometric_los(observer, target, t)
    e1, e2 = tangent_basis(u0, basis_reference)

    obs = Observation(
        t=float(t),
        observer=observer,
        target=target,
        u_obs=u0.copy(),
        sigma=float(sigma),
        e1=e1,
        e2=e2,
        target_id=target_id,
        pointing_model=SkyFixed() if pointing_model is None else pointing_model,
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
    basis_reference: np.ndarray | None = None,
    pointing_model: PointingModel | None = None,
) -> list[Observation]:
    # A pointing model that is fixed over a campaign passes a single reference
    # here (normally ``stable_tangent_reference`` at campaign start).  Leaving
    # it unset preserves the published Phase 1 sky-east/north convention.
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
            basis_reference,
            pointing_model,
        )
        for t in times
    ]


def sigma_from_arcsec(arcsec: float) -> float:
    return float(arcsec) * ARCSEC
