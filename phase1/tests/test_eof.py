"""Sentinel-3 EOF reader tests.

The real product from Copernicus Data Space is ``*.EOF``, not SP3.  These tests
pin the two things that differ from SP3: UTC timestamps (not GPS labels) and
units carried in XML attributes.  The final test writes a known LEO orbit as
EOF and reads it back through ``Sp3Ephemeris``, so the real-observer path is
exercised end to end.
"""

import numpy as np
from astropy.time import Time

from leo_obs.constants import DEG, WGS84_A
from leo_obs.eof import parse_eof
from leo_obs.frames import configure_iers, gcrs_to_itrs, gps_from_isot
from leo_obs.orbits import CircularOrbit, Sp3Ephemeris, load_orbit_series

UTC = ["2026-01-01T00:00:00.000000", "2026-01-01T00:00:30.000000"]


def _eof_text(pos, vel, utc=UTC, pos_unit="m", vel_unit="m/s",
              frame="EARTH_FIXED", name="S3A_OPER_AUX_POEORB_TEST.EOF") -> str:
    osvs = []
    for t, p, v in zip(utc, pos, vel):
        osvs.append(
            "<OSV>"
            f"<UTC>{t}</UTC>"
            f'<X unit="{pos_unit}">{p[0]:.6f}</X>'
            f'<Y unit="{pos_unit}">{p[1]:.6f}</Y>'
            f'<Z unit="{pos_unit}">{p[2]:.6f}</Z>'
            f'<VX unit="{vel_unit}">{v[0]:.6f}</VX>'
            f'<VY unit="{vel_unit}">{v[1]:.6f}</VY>'
            f'<VZ unit="{vel_unit}">{v[2]:.6f}</VZ>'
            "</OSV>"
        )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>'
        "<Earth_Explorer_File>"
        "<Earth_Explorer_Header>"
        f"<Fixed_Header><File_Name>{name}</File_Name></Fixed_Header>"
        "<Variable_Header>"
        f"<Ref_Frame>{frame}</Ref_Frame>"
        "<Time_Reference>UTC</Time_Reference>"
        "</Variable_Header>"
        "</Earth_Explorer_Header>"
        '<Data_Block type="xml">'
        f'<List_of_OSVs count="{len(utc)}">' + "".join(osvs) + "</List_of_OSVs>"
        "</Data_Block>"
        "</Earth_Explorer_File>"
    )


POS = np.array([[7.0e6, 0.1e6, -0.2e6], [6.999e6, 0.11e6, -0.199e6]])
VEL = np.array([[0.1, 7.5e3, -0.2], [0.2, 7.4e3, -0.3]])


def test_parse_eof_reads_utc_times_and_si_values():
    d = parse_eof(_eof_text(POS, VEL))

    assert d.sat_id == "S3A"
    np.testing.assert_allclose(d.pos_ecef, POS, rtol=0, atol=1e-6)
    np.testing.assert_allclose(d.vel_ecef, VEL, rtol=0, atol=1e-6)

    expected = np.array([Time(t, scale="utc").gps for t in UTC])
    np.testing.assert_allclose(d.times, expected, rtol=0, atol=1e-6)
    assert abs((d.times[1] - d.times[0]) - 30.0) < 1e-6


def test_parse_eof_honours_km_units():
    d = parse_eof(
        _eof_text(POS / 1e3, VEL / 1e3, pos_unit="km", vel_unit="km/s")
    )
    np.testing.assert_allclose(d.pos_ecef, POS, rtol=0, atol=1e-3)
    np.testing.assert_allclose(d.vel_ecef, VEL, rtol=0, atol=1e-3)


def test_parse_eof_rejects_inertial_frame():
    text = _eof_text(POS, VEL, frame="INERTIAL")
    try:
        parse_eof(text)
    except ValueError as exc:
        assert "not Earth-fixed" in str(exc)
    else:
        raise AssertionError("inertial EOF should be rejected")


def test_parse_eof_rejects_satellite_mismatch():
    try:
        parse_eof(_eof_text(POS, VEL, name="S3B_OPER_AUX_POEORB_TEST.EOF"), sat_id="S3A")
    except ValueError as exc:
        assert "S3B" in str(exc)
    else:
        raise AssertionError("satellite mismatch should be rejected")


def test_parse_eof_rejects_unrecognised_satellite_name():
    try:
        parse_eof(_eof_text(POS, VEL, name="UNKNOWN_OPER_AUX_POEORB_TEST.EOF"))
    except ValueError as exc:
        assert "cannot infer satellite id" in str(exc)
    else:
        raise AssertionError("unknown satellite should be rejected, not defaulted")


def test_parse_eof_rejects_missing_time_reference():
    text = _eof_text(POS, VEL).replace(
        "<Time_Reference>UTC</Time_Reference>", ""
    )
    try:
        parse_eof(text)
    except ValueError as exc:
        assert "Time_Reference" in str(exc)
    else:
        raise AssertionError("missing Time_Reference should be rejected")


def test_eof_leo_roundtrip_through_sp3_ephemeris():
    configure_iers(auto_download=False)
    t0 = gps_from_isot("2026-01-01T00:00:00")
    times = t0 + np.arange(0.0, 600.0, 30.0)

    orbit = CircularOrbit(
        a=WGS84_A + 800.0e3, inc=98.6 * DEG, raan=0.3, arglat0=0.1, epoch=float(times[0])
    )
    r, v = orbit.state_many(times)
    p_itrs, v_itrs = gcrs_to_itrs(r, v, times)

    utc = [Time(float(t), format="gps").utc.isot for t in times]
    d = parse_eof(_eof_text(p_itrs, v_itrs, utc=utc))
    eph = Sp3Ephemeris(d)

    r_mid, v_mid = eph.state(times[5] + 15.0)
    assert 7.3e3 < np.linalg.norm(v_mid) < 7.6e3
    assert 7.15e6 < np.linalg.norm(r_mid) < 7.21e6


def test_load_orbit_series_concatenates_and_dedups(tmp_path):
    a = tmp_path / "a.EOF"
    b = tmp_path / "b.EOF"
    a.write_text(_eof_text(POS[:1], VEL[:1], utc=UTC[:1]))
    b.write_text(_eof_text(POS, VEL, utc=UTC))

    d = load_orbit_series([a, b], sat_id="S3A")
    assert len(d.times) == 2  # one overlapping epoch dropped
    np.testing.assert_allclose(d.times, np.sort(d.times))
