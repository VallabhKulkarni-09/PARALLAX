import numpy as np

from leo_obs.constants import ARCSEC, DEG, WGS84_A
from leo_obs.fisher import analyse
from leo_obs.model import build_observations
from leo_obs.orbits import CircularOrbit

T0 = 1.0e9
SIGMA = 0.2 * ARCSEC

OBS = CircularOrbit(a=WGS84_A + 814e3, inc=98.65 * DEG, raan=0.0, arglat0=0.0, epoch=T0)
TGT_A = CircularOrbit(a=WGS84_A + 1000e3, inc=49.8 * DEG, raan=40 * DEG, arglat0=0.0, epoch=T0)
TGT_B = CircularOrbit(a=WGS84_A + 700e3, inc=70.0 * DEG, raan=210 * DEG, arglat0=0.5, epoch=T0)
TGT_C = CircularOrbit(a=WGS84_A + 800e3, inc=98.6 * DEG, raan=80 * DEG, arglat0=1.0, epoch=T0)


def _single_target(arc_s, n=10):
    times = T0 + 3000.0 + np.linspace(-arc_s / 2, arc_s / 2, n)
    return build_observations(OBS, TGT_A, times, SIGMA)


def _mixed():
    observations = []
    for tgt in (TGT_A, TGT_B, TGT_C):
        times = T0 + 3000.0 + np.linspace(-30.0, 30.0, 8)
        observations.extend(build_observations(OBS, tgt, times, SIGMA))
    return observations


def test_single_observation_is_rank_two():
    ob = _single_target(2.0, n=1)
    assert analyse(ob).rank == 2


def test_short_arc_single_target_is_degenerate():
    ob = _single_target(2.0, n=10)
    result = analyse(ob)
    # Either the system is outright rank-deficient, or the timing and pointing
    # directions are almost perfectly correlated.  Both mean "not separable".
    assert result.rank < 3 or result.max_timing_pointing_correlation > 0.99


def test_mixed_geometry_is_well_conditioned():
    result = analyse(_mixed())
    assert result.rank == 3
    assert result.max_timing_pointing_correlation < 0.99
    assert result.crlb is not None


def test_correlation_is_invariant_to_parameter_scaling():
    rng = np.random.default_rng(0)
    A = rng.normal(size=(3, 3))
    F = A.T @ A + 3.0 * np.eye(3)

    cov = np.linalg.inv(F)
    d = np.sqrt(np.diag(cov))
    c1 = cov / np.outer(d, d)

    S = np.diag([1.0e-3, 1.0e-6, 1.0e-6])
    Fs = S @ F @ S
    covs = np.linalg.inv(Fs)
    ds = np.sqrt(np.diag(covs))
    c2 = covs / np.outer(ds, ds)

    np.testing.assert_allclose(c1, c2, atol=1e-12)


def test_star_solution_prior_reduces_timing_pointing_correlation():
    observations = _single_target(2.0, n=10)
    weak = analyse(observations, pointing_prior_sigma=20.0 * ARCSEC)
    strong = analyse(observations, pointing_prior_sigma=0.1 * ARCSEC)
    assert weak.rank == strong.rank == 3
    assert strong.max_timing_pointing_correlation < weak.max_timing_pointing_correlation
    assert strong.crlb_dt_ms < weak.crlb_dt_ms
