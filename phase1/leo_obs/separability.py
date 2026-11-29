"""Closed-form timing/pointing separability for the sky-fixed model."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .model import Observation, timing_column


@dataclass(frozen=True)
class SkyFixedSeparability:
    """Closed-form diagnostics for equal-noise sky-fixed observations."""

    mean_timing_column: np.ndarray
    covariance_timing_column: np.ndarray
    predicted_correlation: np.ndarray
    predicted_max_correlation: float
    sigma_dt: float


def sky_fixed_separability(observations: list[Observation]) -> SkyFixedSeparability:
    """Eliminate constant east/north bias columns from the Fisher system.

    For equal per-axis noise, information on timing is ``N trace(Cov(g))/σ²``.
    The two timing/pointing correlations are the componentwise mean-motion to
    total-motion ratios.  ``g`` is the timing residual column.
    """
    if not observations:
        raise ValueError("at least one observation is required")
    sigmas = np.array([o.sigma for o in observations], dtype=float)
    if not np.allclose(sigmas, sigmas[0]):
        raise ValueError("closed form requires equal per-axis observation noise")
    g = np.array([timing_column(o) for o in observations])
    mean = g.mean(axis=0)
    centered = g - mean
    cov = centered.T @ centered / len(g)
    trace_cov = float(np.trace(cov))
    denom = trace_cov + mean**2
    corr = np.divide(mean, np.sqrt(denom), out=np.full(2, np.nan), where=denom > 0)
    info = len(g) * trace_cov / sigmas[0] ** 2
    return SkyFixedSeparability(
        mean_timing_column=mean,
        covariance_timing_column=cov,
        predicted_correlation=corr,
        predicted_max_correlation=float(np.nanmax(np.abs(corr))),
        sigma_dt=float(1.0 / np.sqrt(info)) if info > 0 else float("inf"),
    )
