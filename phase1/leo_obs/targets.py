"""Calibration targets and their orbit-error priors.

A clock bias and an along-track target error look almost the same
(``dt ≈ δs / v``), so the timing result is only as good as the target orbits.
Each target carries a product class, and the class sets the 1-sigma prior on a
constant radial / along-track / cross-track (RTN) offset.

The prior values are order-of-magnitude **assumptions**, not measurements.
Replace them with the stated accuracy of the products you actually use:

  ============== ======================= ==================================
  class          (R, T, N) 1-sigma, m    basis
  ============== ======================= ==================================
  gnss-igs       0.025, 0.025, 0.025     IGS rapid/final orbits, ~2.5 cm
  leo-pod        0.03, 0.05, 0.05        LEO precise orbit determination
  slr-precise    0.01, 0.02, 0.02        post-fit orbit from laser ranging
  slr-cpf        1, 10, 1                ILRS CPF *prediction*, a few days
  tle            100, 1000, 200          two-line elements, near epoch
  ============== ======================= ==================================
"""

from __future__ import annotations

import glob
import os
from dataclasses import dataclass, replace

import numpy as np

from .cpf import parse_cpf
from .interp import LagrangeEphemeris
from .orbits import Sp3Ephemeris, _concat_records, load_orbit_series, read_orbit_text
from .sp3 import parse_sp3

ORBIT_PRIORS_M: dict[str, tuple[float, float, float]] = {
    "gnss-igs": (0.025, 0.025, 0.025),
    "leo-pod": (0.03, 0.05, 0.05),
    "slr-precise": (0.01, 0.02, 0.02),
    "slr-cpf": (1.0, 10.0, 1.0),
    "tle": (100.0, 1000.0, 200.0),
}


@dataclass(frozen=True)
class Target:
    name: str
    group: str                      # "leo", "slr", "gnss" (geometry family)
    orbit_class: str                # key of ORBIT_PRIORS_M
    ephemeris: object
    max_range_m: float | None = None

    @property
    def prior_m(self) -> tuple[float, float, float]:
        return ORBIT_PRIORS_M[self.orbit_class]

    def with_class(self, orbit_class: str) -> "Target":
        if orbit_class not in ORBIT_PRIORS_M:
            raise ValueError(f"unknown orbit class {orbit_class!r}")
        return replace(self, orbit_class=orbit_class)


def _files(path: str, patterns: tuple[str, ...]) -> list[str]:
    out: list[str] = []
    for pat in patterns:
        out.extend(glob.glob(os.path.join(path, pat)))
    return sorted(set(out))


def load_leo_targets(track_b_dir: str, max_range_m: float = 4.0e6) -> list[Target]:
    """CryoSat-2, Swarm-A and Swarm-B precise orbits (ESA NSO SP3)."""
    spec = (("cryosat-2", "cryosat2", "L12"), ("swarm-a", "swarm-a", "L47"), ("swarm-b", "swarm-b", "L48"))
    out = []
    for name, sub, sid in spec:
        files = _files(os.path.join(track_b_dir, sub), ("*.sp3", "*.sp3.gz"))
        if not files:
            continue
        out.append(Target(name, "leo", "leo-pod", Sp3Ephemeris(load_orbit_series(files, sid)), max_range_m))
    return out


def load_gnss_targets(directory: str, constellation: str = "G", max_range_m: float | None = None) -> list[Target]:
    """GNSS satellites from IGS SP3 files, one Lagrange ephemeris each."""
    files = _files(directory, ("*.SP3", "*.SP3.gz", "*.sp3", "*.sp3.gz"))
    if not files:
        return []
    per_sat: dict[str, list] = {}
    for path in files:
        for sid, rec in parse_sp3(read_orbit_text(path)).items():
            if sid.startswith(constellation):
                per_sat.setdefault(sid, []).append(rec)
    out = []
    for sid in sorted(per_sat):
        data = _concat_records(per_sat[sid], sid)
        if len(data.times) < 20:
            continue
        out.append(Target(sid, "gnss", "gnss-igs", LagrangeEphemeris(data), max_range_m))
    return out


def load_cpf_targets(directory: str, orbit_class: str = "slr-cpf", max_range_m: float | None = None) -> list[Target]:
    """Laser-ranging targets from ILRS CPF prediction files (one per target)."""
    out = []
    for path in _files(directory, ("*.dgf", "*.sgf", "*.hts", "*.cpf", "*.npt")):
        header, data = parse_cpf(read_orbit_text(path))
        out.append(Target(header.target, "slr", orbit_class, LagrangeEphemeris(data), max_range_m))
    return out


def cached(label: str, inputs: list[str], builder, cache_dir: str | None):
    """Build-or-load a parsed ephemeris object.

    Parsing a six-day SP3/EOF series and rotating it to GCRS takes minutes
    (one astropy time conversion per epoch).  The result is pickled under a
    key made of the loader label and each input's name, size and mtime, so a
    changed or replaced file always triggers a rebuild.
    """
    if cache_dir is None:
        return builder()
    import hashlib
    import pickle

    h = hashlib.sha256(label.encode())
    for p in sorted(inputs):
        st = os.stat(p)
        h.update(f"{os.path.basename(p)}:{st.st_size}:{st.st_mtime_ns}".encode())
    path = os.path.join(cache_dir, f"{label}-{h.hexdigest()[:16]}.pkl")
    if os.path.exists(path):
        with open(path, "rb") as fh:
            return pickle.load(fh)
    obj = builder()
    os.makedirs(cache_dir, exist_ok=True)
    with open(path + ".tmp", "wb") as fh:
        pickle.dump(obj, fh)
    os.replace(path + ".tmp", path)
    return obj


def common_window(ephemerides, margin_s: float = 120.0) -> tuple[float, float]:
    """Largest window covered by every ephemeris, shrunk by ``margin_s``."""
    t0 = max(float(np.min(e.t)) for e in ephemerides) + margin_s
    t1 = min(float(np.max(e.t)) for e in ephemerides) - margin_s
    if t1 <= t0:
        raise ValueError("ephemerides have no common coverage")
    return t0, t1
