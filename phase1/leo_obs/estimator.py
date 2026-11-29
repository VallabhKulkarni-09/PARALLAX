"""Batch weighted least-squares estimator (Gauss-Newton).

Used only to validate the forward model and the Fisher predictions: if the
estimator recovers an injected bias with an error consistent with the
Cramer-Rao bound, the Jacobian and noise model are self-consistent.  It is not
the deliverable by itself.
"""

from __future__ import annotations

import numpy as np

from .model import Observation, jacobian, residual


def fit(
    observations: list[Observation],
    x0: np.ndarray | None = None,
    max_iter: int = 50,
    tol: float = 5e-7,
) -> tuple[np.ndarray, np.ndarray, int]:
    """Return ``(x_hat, covariance, n_iter)``.

    The default step tolerance is 0.5 µs (in the mixed units of the state
    vector).  The finite-difference Jacobian has a noise floor around
    10⁻⁷–10⁻⁶ in the step norm, so tightening below that only produces a limit
    cycle: the estimate is stable to far better than any physically relevant
    timing bias, but the step never becomes numerically zero.
    """
    x = np.zeros(3) if x0 is None else np.asarray(x0, dtype=float).copy()

    for it in range(max_iter):
        F = np.zeros((3, 3))
        g = np.zeros(3)
        for obs in observations:
            J = jacobian(obs, x)
            r = residual(obs, x)
            W = np.eye(2) / obs.sigma**2
            F += J.T @ W @ J
            g += J.T @ W @ r

        dx = np.linalg.lstsq(F, -g, rcond=None)[0]
        x = x + dx
        if np.linalg.norm(dx) < tol:
            break

    cov = np.linalg.pinv(F)
    return x, cov, it + 1
