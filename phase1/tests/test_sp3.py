import gzip

import numpy as np

from leo_obs.orbits import check_coverage, load_orbit_series, load_sp3_series, read_orbit_text
from leo_obs.sp3 import parse_sp3


def _p(sid, x, y, z):
    return f"P{sid:>3s}{x:14.6f}{y:14.6f}{z:14.6f}"


def _v(sid, vx, vy, vz):
    return f"V{sid:>3s}{vx:14.6f}{vy:14.6f}{vz:14.6f}"


def _sample() -> str:
    return "\n".join(
        [
            "#cP2026 01 01 00 00 00.00000000      96 ORBIT IGb08 HLM  IGS",
            "## 2262 432000.00000000   900.00000000 48077 0.0000000000000",
            "+    2   G01G02",
            "*  2026  1  1  0  0  0.00000000",
            _p("G01", 7000.0, 100.0, -200.0),
            _p("G02", 0.0, 0.0, 0.0),
            _v("G01", 0.1, 7.5, -0.2),
            "*  2026  1  1  0 15  0.00000000",
            _p("G01", 6999.0, 110.0, -199.0),
            _v("G01", 0.1, 7.5, -0.2),
            "EOF",
        ]
    )


SAMPLE = _sample()


def test_parse_positions_and_units():
    data = parse_sp3(SAMPLE)
    assert set(data) == {"G01"}
    g = data["G01"]
    assert g.times.shape == (2,)
    np.testing.assert_allclose(g.pos_ecef[0], [7.000e6, 0.100e6, -0.200e6])
    np.testing.assert_allclose(g.vel_ecef[0], [0.01, 0.75, -0.02])


def test_missing_record_is_dropped():
    data = parse_sp3(SAMPLE)
    assert "G02" not in data


def test_epochs_are_gps_seconds():
    data = parse_sp3(SAMPLE)
    g = data["G01"]
    assert g.times[1] - g.times[0] == 900.0


def test_gps_epoch_matches_utc_crosscheck():
    from astropy.time import Time

    data = parse_sp3(SAMPLE)
    # GPS label 2026-01-01T00:00:00 corresponds to UTC 2025-12-31T23:59:42.
    ref = Time("2025-12-31T23:59:42", format="isot", scale="utc").gps
    np.testing.assert_allclose(data["G01"].times[0], ref, atol=1e-6)


def test_velocity_absent_falls_back_to_none():
    text = "\n".join(line for line in SAMPLE.splitlines() if not line.startswith("VG01"))
    data = parse_sp3(text)
    assert data["G01"].vel_ecef is None


def test_gzipped_sp3_reads_through_both_loaders(tmp_path):
    """ESA distributes LEO SP3 files as ``*.sp3.gz``; both loaders must accept them."""
    path = tmp_path / "261029.cs2.v4.sp3.gz"
    with gzip.open(path, "wt") as fh:
        fh.write(SAMPLE)

    assert read_orbit_text(path).startswith("#cP")

    a = load_sp3_series([path], "G01")
    b = load_orbit_series([path], "G01")
    for d in (a, b):
        assert d.sat_id == "G01"
        assert len(d.times) == 2
        np.testing.assert_allclose(d.pos_ecef[0], [7.000e6, 0.100e6, -0.200e6])


def test_coverage_check_reports_endpoint_and_internal_gaps():
    data = parse_sp3(SAMPLE)["G01"]
    start, end = data.times
    complete = check_coverage(data, start, end)
    assert complete.complete
    assert complete.cadence_s == 900.0

    late = check_coverage(data, start - 1.0, end)
    assert not late.complete
    assert not late.start_covered

    data.times = np.array([start, end, end + 900.0, end + 2700.0])
    gap = check_coverage(data, start, data.times[-1])
    assert not gap.complete
    assert gap.gaps == ((end + 900.0, end + 2700.0),)
