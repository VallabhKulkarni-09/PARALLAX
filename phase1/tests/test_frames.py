"""Frame and real-SP3-path tests.

The SP3 reader and the GCRS transform are only useful together, so these tests
close the loop: take a known LEO orbit in GCRS, write it out as SP3 (ITRS), read
it back through the parser and ``Sp3Ephemeris``, and check that the orbit comes
back with the right position and speed.  A one-way transform can be wrong in a
way that still looks plausible; the round trip is the real check.
"""

import numpy as np
from astropy.time import Time, TimeDelta

from leo_obs.constants import DEG, WGS84_A
from leo_obs.frames import (
    configure_iers,
    gcrs_to_itrs,
    gps_from_isot,
    itrs_to_gcrs,
)
from leo_obs.orbits import CircularOrbit, Sp3Ephemeris
from leo_obs.sp3 import parse_sp3

GPS_EPOCH_TAI = Time("1980-01-06T00:00:00", scale="tai")


def _leo(epoch: float) -> CircularOrbit:
    return CircularOrbit(
        a=WGS84_A + 800.0e3,
        inc=98.6 * DEG,
        raan=0.3,
        arglat0=0.1,
        epoch=epoch,
    )


def _epoch_line(t_gps: float) -> str:
    """Format a GPS second as the calendar label ``gps_from_isot`` inverts."""
    tm = GPS_EPOCH_TAI + TimeDelta(float(t_gps), format="sec")
    y, mo, d, h, mi, s = tm.ymdhms
    return f"* {int(y):4d} {int(mo):2d} {int(d):2d} {int(h):2d} {int(mi):2d} {s:011.8f}"


def _sp3_text(times, pos_itrs_m, vel_itrs_mps, sid="L01") -> str:
    lines = ["#cP2026 01 01 00 00 00.00000000      96 ORBIT IGb08 HLM  IGS"]
    for t, p, v in zip(times, pos_itrs_m, vel_itrs_mps):
        lines.append(_epoch_line(t))
        lines.append(
            f"P{sid:>3s}{p[0] / 1e3:14.6f}{p[1] / 1e3:14.6f}{p[2] / 1e3:14.6f}"
        )
        lines.append(
            f"V{sid:>3s}{v[0] * 10.0:14.6f}{v[1] * 10.0:14.6f}{v[2] * 10.0:14.6f}"
        )
    lines.append("EOF")
    return "\n".join(lines)


def test_gcrs_itrs_roundtrip_for_leo():
    configure_iers(auto_download=False)
    t0 = gps_from_isot("2026-01-01T00:00:00")
    times = t0 + np.arange(0.0, 600.0, 30.0)

    orbit = _leo(float(times[0]))
    r, v = orbit.state_many(times)

    p_itrs, v_itrs = gcrs_to_itrs(r, v, times)
    r_back, v_back = itrs_to_gcrs(p_itrs, v_itrs, times)

    assert np.max(np.linalg.norm(r_back - r, axis=1)) < 1.0e-2  # 1 cm
    assert np.max(np.linalg.norm(v_back - v, axis=1)) < 1.0e-3  # 1 mm/s


def test_sp3_leo_roundtrip_recovers_orbit_and_speed():
    configure_iers(auto_download=False)
    t0 = gps_from_isot("2026-01-01T00:00:00")
    times = t0 + np.arange(0.0, 600.0, 30.0)

    orbit = _leo(float(times[0]))
    r, v = orbit.state_many(times)
    p_itrs, v_itrs = gcrs_to_itrs(r, v, times)

    data = parse_sp3(_sp3_text(times, p_itrs, v_itrs))["L01"]
    assert data.vel_ecef is not None
    eph = Sp3Ephemeris(data)

    # At an exact node the interpolant must reproduce the input orbit.
    k = 5
    r_k, v_k = eph.state(times[k])
    assert np.linalg.norm(r_k - r[k]) < 1.0  # metre
    assert np.linalg.norm(v_k - v[k]) < 1.0e-2  # cm/s

    # Between nodes the interpolant must still give LEO speed (~7.45 km/s),
    # not a stationary Earth-fixed track or a GNSS-like 3.9 km/s.
    r_mid, v_mid = eph.state(times[5] + 15.0)
    assert 7.3e3 < np.linalg.norm(v_mid) < 7.6e3
    assert 7.15e6 < np.linalg.norm(r_mid) < 7.21e6


def test_sp3_position_only_falls_back_to_spline():
    configure_iers(auto_download=False)
    t0 = gps_from_isot("2026-01-01T00:00:00")
    times = t0 + np.arange(0.0, 600.0, 30.0)

    orbit = _leo(float(times[0]))
    r, v = orbit.state_many(times)
    p_itrs, _ = gcrs_to_itrs(r, v, times)

    text = _sp3_text(times, p_itrs, v * 0.0)  # zero velocities = missing
    data = parse_sp3(text)["L01"]
    assert data.vel_ecef is None

    eph = Sp3Ephemeris(data)
    r_mid, v_mid = eph.state(times[5] + 15.0)
    assert 7.3e3 < np.linalg.norm(v_mid) < 7.6e3
