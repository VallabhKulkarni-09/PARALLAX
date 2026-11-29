"""Pointing-error models for the joint timing/pointing estimator.

All models expose two fitted angles so their results remain directly comparable
to Phase 1.  They return the first-order inertial displacement of a nominal
line of sight for those angles; ``model.predict`` normalises the result.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol, TYPE_CHECKING

import numpy as np

from .geometry import tangent_basis, unit

if TYPE_CHECKING:
    from .model import Observation


class PointingModel(Protocol):
    """Maps the two fitted pointing coordinates into inertial LOS motion."""

    name: str

    def displacement(self, obs: "Observation", t: float, u: np.ndarray, bias: np.ndarray) -> np.ndarray:
        """Return the first-order inertial LOS displacement."""


@dataclass(frozen=True)
class SkyFixed:
    """Historical Phase 1 model: constant east/north offset per observation."""

    name: str = "sky-fixed"

    def displacement(self, obs: "Observation", t: float, u: np.ndarray, bias: np.ndarray) -> np.ndarray:
        return float(bias[0]) * obs.e1 + float(bias[1]) * obs.e2


@dataclass(frozen=True)
class InertialRotation:
    """A constant small rotation about two fixed inertial axes.

    The axes span the plane normal to ``reference_los``.  Rotation about the
    reference LOS is intentionally omitted: it is a camera-roll degree of
    freedom and cannot move a point source on its own line of sight.
    """

    reference_los: np.ndarray
    name: str = "inertial-rotation"

    def __post_init__(self) -> None:
        object.__setattr__(self, "reference_los", unit(np.asarray(self.reference_los, dtype=float)))

    @classmethod
    def from_observation(cls, obs: "Observation") -> "InertialRotation":
        return cls(obs.u_obs)

    def displacement(self, obs: "Observation", t: float, u: np.ndarray, bias: np.ndarray) -> np.ndarray:
        a1, a2 = tangent_basis(self.reference_los)
        omega = float(bias[0]) * a1 + float(bias[1]) * a2
        return np.cross(omega, u)


class AttitudeLaw(Protocol):
    name: str

    def camera_to_inertial(self, obs: "Observation", t: float, u: np.ndarray) -> np.ndarray:
        """Return a right-handed camera-to-inertial rotation matrix."""


def _frame_from_boresight(boresight: np.ndarray, preferred_x: np.ndarray) -> np.ndarray:
    z = unit(boresight)
    x = preferred_x - z * float(z @ preferred_x)
    if np.linalg.norm(x) < 1e-10:
        x, _ = tangent_basis(z)
    else:
        x = unit(x)
    y = unit(np.cross(z, x))
    return np.column_stack((x, y, z))


@dataclass(frozen=True)
class LVLH:
    """Nadir-pointing camera frame with along-track x axis."""

    name: str = "lvlh"

    def camera_to_inertial(self, obs: "Observation", t: float, u: np.ndarray) -> np.ndarray:
        r, v = obs.observer.state(t)
        return _frame_from_boresight(-r, v)


@dataclass(frozen=True)
class TargetTracking:
    """Camera frame whose boresight follows the nominal target direction."""

    name: str = "target-tracking"

    def camera_to_inertial(self, obs: "Observation", t: float, u: np.ndarray) -> np.ndarray:
        _, v = obs.observer.state(t)
        return _frame_from_boresight(u, v)


@dataclass(frozen=True)
class BodyFixed:
    """Constant yaw/pitch mounting error in a camera frame supplied by an attitude law."""

    attitude: AttitudeLaw
    name: str = "body-fixed"

    def displacement(self, obs: "Observation", t: float, u: np.ndarray, bias: np.ndarray) -> np.ndarray:
        frame = self.attitude.camera_to_inertial(obs, t, u)
        # Camera-frame rotations about x/y; roll about boresight is unobservable.
        omega = float(bias[0]) * frame[:, 0] + float(bias[1]) * frame[:, 1]
        return np.cross(omega, u)


def make_pointing_model(name: str, reference_los: np.ndarray) -> PointingModel:
    """Build one of the supported comparison models from a CLI-friendly name."""
    if name == "sky-fixed":
        return SkyFixed()
    if name == "inertial-rotation":
        return InertialRotation(reference_los)
    if name == "body-fixed-lvlh":
        return BodyFixed(LVLH())
    if name == "body-fixed-target-tracking":
        return BodyFixed(TargetTracking())
    raise ValueError(f"unknown pointing model {name!r}")
