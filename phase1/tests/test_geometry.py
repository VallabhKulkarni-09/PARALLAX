import numpy as np

from leo_obs.constants import C_LIGHT
from leo_obs.geometry import aberrate, light_time_solve, tangent_basis, unit


class FixedEphemeris:
    """Constant position/velocity, for closed-form checks."""

    def __init__(self, r, v=None):
        self.r = np.asarray(r, dtype=float)
        self.v = np.zeros(3) if v is None else np.asarray(v, dtype=float)

    def state(self, t):
        return self.r, self.v


def test_light_time_matches_range_over_c_for_static_pair():
    observer = FixedEphemeris([0.0, 0.0, 0.0])
    target = FixedEphemeris([1.0e6, 0.0, 0.0])
    tau, r_t, r_o, v_o = light_time_solve(observer, target, 0.0)
    assert abs(tau - 1.0e6 / C_LIGHT) < 1e-15
    np.testing.assert_allclose(r_t, [1.0e6, 0.0, 0.0])


def test_light_time_is_positive_and_converges():
    observer = FixedEphemeris([0.0, 0.0, 0.0])
    target = FixedEphemeris([0.0, 1.0e6, 0.0], v=[0.0, 0.0, 7.5e3])
    tau, *_ = light_time_solve(observer, target, 0.0)
    assert 0.0 < tau < 0.01


def test_aberration_magnitude_is_about_v_over_c():
    u = np.array([1.0, 0.0, 0.0])
    v = np.array([0.0, 7.5e3, 0.0])          # perpendicular, 7.5 km/s
    p = aberrate(u, v)
    shift = np.arccos(np.clip(unit(p) @ u, -1.0, 1.0))
    expected = 7.5e3 / C_LIGHT
    assert abs(shift - expected) / expected < 1e-3


def test_aberration_matches_erfa_ab():
    erfa = __import__("erfa")
    u = unit(np.array([0.3, 0.7, -0.2]))
    v = np.array([1.2e3, -7.1e3, 2.0e3])
    beta = v / C_LIGHT
    bm1 = np.sqrt(1.0 - beta @ beta)
    p_ref = np.asarray(erfa.ab(u, beta, 1.0e9, bm1))
    p_mine = aberrate(u, v)
    np.testing.assert_allclose(p_mine, p_ref, atol=1e-12)


def test_tangent_basis_is_orthonormal_and_orthogonal_to_los():
    for u in (
        unit(np.array([1.0, 0.0, 0.0])),
        unit(np.array([0.0, 0.0, 1.0])),          # near-pole fallback
        unit(np.array([0.3, -0.4, 0.8])),
    ):
        e1, e2 = tangent_basis(u)
        assert abs(np.linalg.norm(e1) - 1.0) < 1e-12
        assert abs(np.linalg.norm(e2) - 1.0) < 1e-12
        assert abs(e1 @ e2) < 1e-12
        assert abs(e1 @ u) < 1e-12
        assert abs(e2 @ u) < 1e-12


def test_fixed_tangent_reference_is_continuous_through_gcrs_pole():
    reference = np.array([1.0, 0.0, 0.0])
    # This arc crosses +z.  The old east-vector fallback flips conventions at
    # the pole; a campaign-fixed reference does not.
    vectors = [unit(np.array([0.0, y, 1.0])) for y in (1e-5, 1e-8, -1e-8, -1e-5)]
    bases = [tangent_basis(u, reference)[0] for u in vectors]
    for before, after in zip(bases, bases[1:]):
        assert before @ after > 0.999999
