"""Own-position direction-sensitivity tests.

The original injection used a single (1,1,1) direction.  These tests pin the
stronger statement: the offset-to-bias map is linear, the timing/pointing split
depends on direction, and the SVD bounds every unit direction.
"""

import numpy as np
import pytest

from leo_obs.constants import ARCSEC
from leo_obs.estimator import fit
from leo_obs.orbits import find_passes
from leo_obs.sweep import (
    OBSERVER,
    T0,
    _nominal_observations,
    _shift_observations,
    _target,
    default_scenarios,
    observer_raan_study,
    own_position_sensitivity,
    own_position_study,
    pass_sampling_study,
    real_observer_inclination_study,
)

MIXED = next(
    s for s in default_scenarios()
    if s.name == "3 targets, 3 passes, mixed incl."
)


@pytest.fixture(scope="module")
def nominal():
    return _nominal_observations(MIXED)


@pytest.fixture(scope="module")
def sens(nominal):
    return own_position_sensitivity(MIXED, nominal=nominal)


def test_own_position_sensitivity_is_linear(nominal, sens):
    obs = _shift_observations(nominal, OBSERVER, np.array([5.0, 0.0, 0.0]))
    x5 = fit(obs)[0]
    np.testing.assert_allclose(x5, 5.0 * sens.matrix[:, 0], rtol=1e-2, atol=1e-10)


def test_own_position_study_matches_sensitivity_map(nominal, sens):
    row = own_position_study(
        MIXED, offsets_m=(5.0,), direction=(0.0, 0.0, 1.0), nominal=nominal
    )[0]
    dt_ms = 5.0 * sens.matrix[0, 2] * 1e3
    point_arcsec = 5.0 * np.hypot(sens.matrix[1, 2], sens.matrix[2, 2]) / ARCSEC

    assert abs(row[1] - dt_ms) < 1e-2  # ms
    assert abs(row[2] - point_arcsec) < 1e-3  # arcsec


def test_own_position_direction_changes_the_split(sens):
    x = sens.matrix[:, 0]
    z = sens.matrix[:, 2]

    # An x-offset moves the clock term; a z-offset is absorbed as pointing.
    assert abs(x[0]) > 10.0 * abs(z[0])
    assert np.hypot(z[1], z[2]) > 3.0 * np.hypot(x[1], x[2])


def test_worst_case_bounds_every_basis_direction(sens):
    pointing = sens.matrix[1:, :] / ARCSEC
    for d in np.eye(3):
        assert np.linalg.norm(pointing @ d) <= (
            sens.pointing_singular_arcsec_per_m[0] + 1e-12
        )
    assert np.linalg.norm(sens.matrix[0]) * 1e3 <= sens.max_timing_ms_per_m + 1e-12


def test_observer_raan_study_reports_spread_and_ordering():
    """The inclination ordering must survive rotating the observer's node."""
    rows = observer_raan_study(
        raans_deg=(0.0, 90.0), passes=1, arc_s=60.0, n_obs=10, days=2.0
    )
    assert len(rows) == 5
    all_polar, diverse = rows[0], rows[3]
    assert len(all_polar[1]) == 2
    assert all_polar[2] > diverse[2]  # medians: all-polar stays degenerate
    assert all_polar[2] > 0.9
    assert diverse[2] < 0.5


def test_real_observer_inclination_study_isolates_inclination():
    rows = real_observer_inclination_study(
        OBSERVER, T0, days=2.0, passes=1, arc_s=60.0, n_obs=10
    )
    assert [r[0] for r in rows] == [
        "all 98.6", "98.6 / 85 / 70", "98.6 / 70 / 50", "98.6 / 60 / 20"
    ]
    assert all(n > 0 for _, n, _ in rows)
    assert rows[0][2] > rows[-1][2]


def test_spread_passes_covers_more_of_the_window_than_first_passes():
    target = _target(800.0, 98.6, 80.0, epoch=T0)
    window = 10.0 * 86400.0
    first = find_passes(OBSERVER, target, T0, T0 + window, dt=30.0,
                        n_passes=3, spread=False)
    spread = find_passes(OBSERVER, target, T0, T0 + window, dt=30.0,
                         n_passes=3, spread=True)

    assert len(first) == len(spread) == 3
    assert spread[0][0] <= first[0][0] + 1.0
    assert spread[-1][0] - spread[0][0] > first[-1][0] - first[0][0]


def test_pass_spreading_removes_the_apparent_inclination_advantage():
    rows = pass_sampling_study(OBSERVER, T0, days=5.0)
    by_label = {r[0]: r for r in rows}

    polar = by_label["all polar (default)"]
    mixed = by_label["mixed incl. (default)"]

    # Clustered first passes make the polar set look degenerate...
    assert polar[1] > 0.9
    # ...but spreading the passes across the window removes that.
    assert polar[2] < 0.6
    assert polar[2] < polar[1]
    # With spread passes the polar set is not worse than the mixed set.
    assert polar[2] <= mixed[2] + 0.1
    assert all(r[3] > 0 for r in rows)
