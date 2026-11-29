"""Reader for Sentinel-3 Earth Observation Files (``*.EOF``).

Copernicus Data Space distributes Sentinel-3 precise orbits as EOF, not SP3.
The payload is simple XML: a ``List_of_OSVs`` of Earth-fixed state vectors.
This module converts that into the same :class:`~leo_obs.sp3.Sp3Data` container
the SP3 reader produces, so everything downstream is format-agnostic.

Two details are easy to get wrong and are handled explicitly:

  * EOF timestamps are **UTC**, not the GPS labels SP3 uses.  They must go
    through ``Time(..., scale="utc")``; applying the SP3 TAI+19 trick here would
    introduce a leap-second error.
  * Position/velocity units are carried in XML attributes.  Sentinel-3 uses
    metres, but the reader honours ``km``/``cm``/``mm`` rather than assuming.

Only Earth-fixed frames are accepted.  An inertial EOF would need a different
transform and is rejected loudly instead of being silently mislabelled.
"""

from __future__ import annotations

import re
import xml.etree.ElementTree as ET

import numpy as np
from astropy.time import Time

from .sp3 import Sp3Data

_POS_FACTORS = {
    "m": 1.0,
    "km": 1.0e3,
    "cm": 1.0e-2,
    "mm": 1.0e-3,
}
_VEL_FACTORS = {
    "m/s": 1.0,
    "km/s": 1.0e3,
    "cm/s": 1.0e-2,
    "mm/s": 1.0e-3,
    "dm/s": 0.1,
}

_EARTH_FIXED = {"earth_fixed", "earthfixed", "ecef", "itrf", "itrf2014", "itrf2008"}


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _unit(text: str | None, default: str) -> str:
    u = (text or default).strip().lower().replace(" ", "")
    u = u.replace("s^-1", "/s").replace("s-1", "/s")
    return u


def _to_si(value: str, unit: str | None, factors: dict[str, float], default: str) -> float:
    u = _unit(unit, default)
    if u not in factors:
        raise ValueError(f"unsupported EOF unit {unit!r}")
    return float(value) * factors[u]


def _find_text(root: ET.Element, name: str) -> str | None:
    for el in root.iter():
        if _local(el.tag) == name and el.text and el.text.strip():
            return el.text.strip()
    return None


def _utc_text(el: ET.Element) -> str:
    """Return the bare UTC epoch from an OSV field.

    Real Sentinel-3 EOF files prefix the value with its scale, e.g.
    ``UTC=2026-10-28T21:59:42``.  Some writers emit a bare ISO string.  Both
    are accepted, but a non-UTC prefix is rejected rather than silently
    reinterpreted.
    """
    text = (el.text or "").strip()
    if "=" in text:
        prefix, value = text.split("=", 1)
        if prefix.strip().upper() != "UTC":
            raise ValueError(f"expected a UTC epoch, got {prefix!r}")
        return value.strip()
    return text


def parse_eof(text: str, sat_id: str | None = None) -> Sp3Data:
    """Parse a Sentinel-3 EOF into an :class:`Sp3Data` (SI units, ECEF)."""
    root = ET.fromstring(text)

    frame = _find_text(root, "Ref_Frame") or _find_text(root, "Reference_Frame")
    if frame is not None and frame.strip().lower() not in _EARTH_FIXED:
        raise ValueError(
            f"EOF reference frame {frame!r} is not Earth-fixed; "
            "this reader only handles ECEF state vectors"
        )

    time_ref_text = _find_text(root, "Time_Reference")
    if time_ref_text is None:
        raise ValueError(
            "EOF is missing Time_Reference; refusing to assume UTC"
        )
    time_ref = time_ref_text.strip().upper()
    if time_ref != "UTC":
        raise ValueError(
            f"EOF time reference {time_ref!r} is not UTC; "
            "extend the reader before using this file"
        )

    osvs = [el for el in root.iter() if _local(el.tag) == "OSV"]
    if not osvs:
        raise ValueError("EOF contains no OSV records")

    times: list[float] = []
    pos: list[tuple[float, float, float]] = []
    vel: list[tuple[float, float, float]] = []
    have_vel = True

    for osv in osvs:
        fields = {_local(child.tag): child for child in osv}
        if "UTC" not in fields:
            raise ValueError("OSV record is missing UTC")
        times.append(float(Time(_utc_text(fields["UTC"]), scale="utc").gps))

        pos.append(
            (
                _to_si(fields["X"].text, fields["X"].get("unit"), _POS_FACTORS, "m"),
                _to_si(fields["Y"].text, fields["Y"].get("unit"), _POS_FACTORS, "m"),
                _to_si(fields["Z"].text, fields["Z"].get("unit"), _POS_FACTORS, "m"),
            )
        )

        if all(k in fields for k in ("VX", "VY", "VZ")):
            vel.append(
                (
                    _to_si(fields["VX"].text, fields["VX"].get("unit"), _VEL_FACTORS, "m/s"),
                    _to_si(fields["VY"].text, fields["VY"].get("unit"), _VEL_FACTORS, "m/s"),
                    _to_si(fields["VZ"].text, fields["VZ"].get("unit"), _VEL_FACTORS, "m/s"),
                )
            )
        else:
            have_vel = False

    if sat_id is None:
        name = _find_text(root, "File_Name") or ""
        m = re.search(r"S3[ABC]", name)
        if m is None:
            raise ValueError(
                "cannot infer satellite id from EOF file name "
                f"{name!r}; pass sat_id explicitly"
            )
        sat_id = m.group(0)
    else:
        name = _find_text(root, "File_Name") or ""
        m = re.search(r"S3[ABC]", name)
        if m is not None and m.group(0) != sat_id:
            raise ValueError(
                f"file is {m.group(0)} but sat_id={sat_id!r} was requested"
            )

    return Sp3Data(
        sat_id,
        np.asarray(times, dtype=float),
        np.asarray(pos, dtype=float),
        np.asarray(vel, dtype=float) if have_vel else None,
    )
