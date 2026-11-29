import numpy as np

from leo_obs.constants import ARCSEC, DEG, WGS84_A
from leo_obs.fisher import analyse
from leo_obs.model import build_observations, numerical_jacobian, timing_column
from leo_obs.orbits import CircularOrbit
from leo_obs.separability import sky_fixed_separability


T0 = 1.0e9
OBS = CircularOrbit(WGS84_A + 814e3, 98.65 * DEG, 0.0, 0.0, T0)
TGT = CircularOrbit(WGS84_A + 1000e3, 49.8 * DEG, 40 * DEG, 0.0, T0)


def test_analytic_timing_column_matches_central_difference():
    observation = build_observations(OBS, TGT, np.array([T0 + 3000.0]), 0.2 * ARCSEC)[0]
    # A 100 ms oracle step avoids subtraction noise in unit-vector residuals.
    numerical = numerical_jacobian(observation, np.zeros(3), step=(1e-1, 1e-6, 1e-6))[:, 0]
    np.testing.assert_allclose(timing_column(observation), numerical, rtol=1e-6, atol=1e-12)


def test_closed_form_matches_fisher_correlation():
    times = T0 + 3000.0 + np.linspace(-300.0, 300.0, 25)
    observations = build_observations(OBS, TGT, times, 0.2 * ARCSEC)
    closed = sky_fixed_separability(observations)
    result = analyse(observations)
    np.testing.assert_allclose(
        closed.predicted_max_correlation,
        result.max_timing_pointing_correlation,
        rtol=1e-6,
    )


import pytest

from leo_obs.pointing import BodyFixed, LVLH
from leo_obs.separability import general_separability
from leo_obs.sweep import build_scenario, default_scenarios


@pytest.mark.parametrize("spread", [False, True])
def test_closed_form_matches_every_default_scenario(spread):
    for scenario in default_scenarios():
        observations, _ = build_scenario(scenario, spread_passes=spread)
        closed = sky_fixed_separability(observations).predicted_max_correlation
        full = analyse(observations).max_timing_pointing_correlation
        assert abs(closed - full) < 5e-4, scenario.name


@pytest.mark.parametrize("model", [None, BodyFixed(LVLH())])
def test_general_separability_matches_fisher_timing_bound(model):
    times = T0 + 3000.0 + np.linspace(-300.0, 300.0, 25)
    observations = build_observations(OBS, TGT, times, 0.2 * ARCSEC, pointing_model=model)
    general = general_separability(observations)
    np.testing.assert_allclose(general.sigma_dt * 1e3, analyse(observations).crlb_dt_ms, rtol=1e-6)
