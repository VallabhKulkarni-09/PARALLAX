"""Reader for ILRS Consolidated Prediction Format (CPF) v1/v2 files.

CPF is the ILRS's prediction format for laser-ranging targets (LAGEOS,
Starlette, LARES, GNSS with retro-reflectors, ...).  Only what the calibration
work needs is read:

  * ``H1``: provider, production date, target name.
  * ``H2``: reference frame and the centre-of-mass flag.
  * ``10``: position records, ``MJD``, seconds of day (UTC), leap-second flag,
    and ITRF X/Y/Z in metres.

Rules that would otherwise go wrong silently:

  * CPF epochs are **UTC**.  They are converted to GPS seconds through astropy.
  * Only direction flag ``0`` (instantaneous, common epoch) is accepted.  Flags
    1/2 are transmit/receive vectors used for lunar targets.
  * Only reference frame ``0`` (geocentric, Earth-fixed ITRF) is accepted.
  * A non-zero leap-second flag is rejected rather than guessed.

Predictions are not precise orbits.  A CPF is good to metres along-track for
LAGEOS and to tens of metres for drag-affected LEO targets after a few days.
The calibration code therefore takes the target-orbit prior from the product
class, not from this file (see :mod:`leo_obs.targets`).
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from astropy.time import Time

from .sp3 import Sp3Data


@dataclass(frozen=True)
class CpfHeader:
    provider: str
    produced: str          # ISO date-hour of production
    target: str
    reference_frame: int
    com_corrected: int


def parse_cpf(text: str, sat_id: str | None = None) -> tuple[CpfHeader, Sp3Data]:
    """Parse CPF text into its header and an ITRS :class:`Sp3Data`."""
    h1 = h2 = None
    mjd: list[int] = []
    sod: list[float] = []
    pos: list[tuple[float, float, float]] = []

    for raw in text.splitlines():
        rec = raw.split()
        if not rec:
            continue
        tag = rec[0].upper()
        if tag == "H1" and h1 is None:
            h1 = rec
        elif tag == "H2" and h2 is None:
            h2 = rec
        elif tag == "10":
            if len(rec) < 8:
                raise ValueError(f"malformed CPF position record: {raw!r}")
            direction, day, sec, leap = int(rec[1]), int(rec[2]), float(rec[3]), int(rec[4])
            if direction != 0:
                raise ValueError(f"CPF direction flag {direction} not supported")
            if leap != 0:
                raise ValueError("CPF leap-second records are not supported")
            mjd.append(day)
            sod.append(sec)
            pos.append((float(rec[5]), float(rec[6]), float(rec[7])))
        elif tag == "99":
            break

    if h1 is None or h2 is None:
        raise ValueError("CPF file is missing its H1 or H2 header")
    if not pos:
        raise ValueError("CPF file contains no position records")

    # H1: H1 CPF version provider yyyy mm dd hh seq sub target ...
    provider = h1[3]
    produced = f"{h1[4]}-{int(h1[5]):02d}-{int(h1[6]):02d}T{int(h1[7]):02d}"
    target = h1[10] if len(h1) > 10 else (sat_id or "unknown")
    # H2: H2 cospar sic norad <start 6> <end 6> step tiv type frame rot com dyn
    if len(h2) < 22:
        raise ValueError("CPF H2 record is too short")
    frame = int(h2[19])
    com = int(h2[21])
    if frame != 0:
        raise ValueError(f"CPF reference frame {frame} is not Earth-fixed ITRF")

    mjd_a = np.asarray(mjd, dtype=float)
    sod_a = np.asarray(sod, dtype=float)
    t = Time(mjd_a, sod_a / 86400.0, format="mjd", scale="utc")
    header = CpfHeader(provider, produced, target, frame, com)
    data = Sp3Data(sat_id or target, np.asarray(t.gps, dtype=float), np.asarray(pos), None)
    return header, data
