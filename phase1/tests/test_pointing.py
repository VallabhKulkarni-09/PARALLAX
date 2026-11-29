import numpy as np

from leo_obs.constants import ARCSEC, DEG, WGS84_A
from leo_obs.estimator import fit
from leo_obs.model import build_observation, build_observations, residual
from leo_obs.orbits import CircularOrbit
from leo_obs.pointing import BodyFixed, InertialRotation, LVLH, SkyFixed, TargetTracking


T0 = 1.0e9
OBS = CircularOrbit(WGS84_A + 814e3, 98.65 * DEG, 0.0, 0.0, T0)
TGT = CircularOrbit(WGS84_A + 1000e3, 49.8 * DEG, 40 * DEG, 0.0, T0)


def test_sky_fixed_default_is_explicit_sky_fixed_model():
    injected = np.array([0.0, 0.4 * ARCSEC, -0.3 * ARCSEC])
    default = build_observation(OBS, TGT, T0 + 3000.0, 0.2 * ARCSEC, injected=injected)
    explicit = build_observation(
        OBS, TGT, T0 + 3000.0, 0.2 * ARCSEC, injected=injected, pointing_model=SkyFixed()
    )
    np.testing.assert_allclose(default.u_obs, explicit.u_obs)


def test_rotation_models_generate_and_fit_their_own_injected_measurement():
    seed = build_observation(OBS, TGT, T0 + 3000.0, 0.2 * ARCSEC)
    models = [InertialRotation.from_observation(seed), BodyFixed(LVLH()), BodyFixed(TargetTracking())]
    injected = np.array([0.0, 0.4 * ARCSEC, -0.3 * ARCSEC])
    for model in models:
        observation = build_observation(
            OBS, TGT, T0 + 3000.0, 0.2 * ARCSEC, injected=injected, pointing_model=model
        )
        assert np.linalg.norm(residual(observation, injected)) < 1e-12


def test_body_fixed_model_recovers_a_noiseless_injection():
    model = BodyFixed(LVLH())
    injected = np.array([2e-3, 0.4 * ARCSEC, -0.3 * ARCSEC])
    times = T0 + 3000.0 + np.linspace(-30.0, 30.0, 12)
    observations = build_observations(
        OBS, TGT, times, 0.2 * ARCSEC, injected=injected, pointing_model=model
    )
    estimate, _, _ = fit(observations)
    np.testing.assert_allclose(estimate, injected, rtol=2e-4, atol=1e-10)
