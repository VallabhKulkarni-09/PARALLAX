"""Fisher information, condition number, and scale-invariant observability.

A warning that matters for interpreting the headline claim: the condition
number of a raw Fisher matrix is **not** unit-invariant.  Mixing seconds and
radians makes kappa depend on the choice of units, so "kappa ~ 1e6" is only
meaningful once a parameter scaling is stated.

This module therefore reports three things:

  * ``rank`` and ``kappa_raw``  -- with units stated explicitly (seconds,
    radians), kept for reference rather than as a headline.
  * ``kappa_scaled``            -- condition number after scaling each parameter
    by ``FISHER_SCALE`` (1 ms, 0.2 arcsec), which is unit-invariant *given the
    scale vector* and is the number that should be quoted.
  * ``correlation``             -- the normalised parameter correlation matrix
    from the inverse Fisher matrix.  This is the cleanest, fully scale-invariant
    measure: ``|rho(dt, pointing)| -> 1`` means the two are degenerate.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .constants import ARCSEC, FISHER_SCALE
from .model import Observation, jacobian


@dataclass
class Observability:
    fisher: np.ndarray
    rank: int
    kappa_raw: float
    kappa_scaled: float
    correlation: np.ndarray | None
    crlb: np.ndarray | None            # 1-sigma, (seconds, rad, rad)

    @property
    def max_timing_pointing_correlation(self) -> float:
        if self.correlation is None:
            return float("nan")
        return float(max(abs(self.correlation[0, 1]), abs(self.correlation[0, 2])))

    @property
    def crlb_dt_ms(self) -> float:
        return float("nan") if self.crlb is None else self.crlb[0] * 1e3

    @property
    def crlb_pointing_arcsec(self) -> float:
        if self.crlb is None:
            return float("nan")
        return float(np.hypot(self.crlb[1], self.crlb[2]) / ARCSEC)


def fisher_matrix(
    observations: list[Observation],
    x0: np.ndarray | None = None,
    pointing_prior_sigma: float | None = None,
) -> tuple[np.ndarray, np.ndarray]:
    """Return information, optionally with a one-axis pointing prior in rad."""
    if x0 is None:
        x0 = np.zeros(3)
    F = np.zeros((3, 3))
    Js = []
    for obs in observations:
        J = jacobian(obs, x0)
        W = np.eye(2) / obs.sigma**2
        F += J.T @ W @ J
        Js.append(J)
    if pointing_prior_sigma is not None:
        if pointing_prior_sigma <= 0:
            raise ValueError("pointing_prior_sigma must be positive")
        F[1:, 1:] += np.eye(2) / float(pointing_prior_sigma) ** 2
    return F, np.array(Js)


def analyse(
    observations: list[Observation],
    x0: np.ndarray | None = None,
    rcond: float = 1e-12,
    pointing_prior_sigma: float | None = None,
) -> Observability:
    F, _ = fisher_matrix(observations, x0, pointing_prior_sigma)

    sv = np.linalg.svd(F, compute_uv=False)
    smax = float(sv[0]) if sv.size else 0.0
    rank = int(np.sum(sv > rcond * smax)) if smax > 0 else 0
    kappa_raw = float(smax / sv[-1]) if sv.size and sv[-1] > 0 else float("inf")

    S = np.diag(np.asarray(FISHER_SCALE, dtype=float))
    Fs = S @ F @ S
    svs = np.linalg.svd(Fs, compute_uv=False)
    kappa_scaled = (
        float(svs[0] / svs[-1]) if svs.size and svs[-1] > 0 else float("inf")
    )

    correlation = None
    crlb = None
    if rank == 3:
        cov = np.linalg.inv(F)
        d = np.sqrt(np.diag(cov))
        correlation = cov / np.outer(d, d)
        crlb = d

    return Observability(
        fisher=F,
        rank=rank,
        kappa_raw=kappa_raw,
        kappa_scaled=kappa_scaled,
        correlation=correlation,
        crlb=crlb,
    )
