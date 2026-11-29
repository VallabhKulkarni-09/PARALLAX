import numpy as np

from leo_obs.constants import ARCSEC, DEG, WGS84_A
from leo_obs.estimator import fit
from leo_obs.model import build_observation, build_observations, jacobian, residual
from leo_obs.orbits import CircularOrbit, ShiftedEphemeris

T0 = 1.0e9

OBS = CircularOrbit(a=WGS84_A + 814e3, inc=98.65 * DEG, raan=0.0, arglat0=0.0, epoch=T0)
TGT_A = CircularOrbit(a=WGS84_A + 1000e3, inc=49.8 * DEG, raan=40 * DEG, arglat0=0.0, epoch=T0)
TGT_B = CircularOrbit(a=WGS84_A + 700e3, inc=70.0 * DEG, raan=210 * DEG, arglat0=0.5, epoch=T0)
TGT_C = CircularOrbit(a=WGS84_A + 800e3, inc=98.6 * DEG, raan=80 * DEG, arglat0=1.0, epoch=T0)


def _obs():
    return build_observation(
        OBS, TGT_A, T0 + 3000.0, sigma=0.2 * ARCSEC, injected=None
    )


def test_residual_vanishes_at_injected_state():
    inj = np.array([5.0e-3, 0.5 * ARCSEC, -0.3 * ARCSEC])
    ob = build_observation(OBS, TGT_A, T0 + 3000.0, 0.2 * ARCSEC, injected=inj)
    assert np.linalg.norm(residual(ob, inj)) < 1e-12


def test_jacobian_is_stable_under_step_halving():
    ob = _obs()
    J1 = jacobian(ob, np.zeros(3), step=(1.0e-2, 1.0e-6, 1.0e-6))
    J2 = jacobian(ob, np.zeros(3), step=(5.0e-3, 5.0e-7, 5.0e-7))
    np.testing.assert_allclose(J1, J2, rtol=1e-4, atol=1e-9)


def test_injection_recovery_is_exact_without_noise():
    inj = np.array([6.0e-3, 0.6 * ARCSEC, -0.5 * ARCSEC])
    sigma = 0.2 * ARCSEC

    observations = []
    for tgt in (TGT_A, TGT_B, TGT_C):
        times = T0 + 3000.0 + np.linspace(-30.0, 30.0, 8)
        observations.extend(
            build_observations(OBS, tgt, times, sigma, injected=inj, rng=None)
        )

    x_hat, _, _ = fit(observations)
    np.testing.assert_allclose(x_hat, inj, rtol=1e-4, atol=1e-10)


def test_shifted_observer_injects_bias_only_when_truth_differs():
    sigma = 0.2 * ARCSEC
    times = T0 + 3000.0 + np.linspace(-30.0, 30.0, 8)

    def fit_with(offset):
        truth = ShiftedEphemeris(OBS, np.asarray(offset, dtype=float))
        observations = []
        for tgt in (TGT_A, TGT_B, TGT_C):
            observations.extend(
                build_observations(
                    OBS, tgt, times, sigma, rng=None, truth_observer=truth
                )
            )
        return fit(observations)[0]

    zero = fit_with([0.0, 0.0, 0.0])
    assert np.linalg.norm(zero) < 1.0e-12

    shifted = fit_with([5.0, 5.0, 5.0])
    assert np.hypot(shifted[1], shifted[2]) > 0.01 * ARCSEC  # pointing absorbs it
    assert abs(shifted[0]) < 1.0e-3  # timing stays sub-millisecond
