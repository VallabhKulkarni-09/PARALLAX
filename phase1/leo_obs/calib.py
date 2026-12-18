"""Calibration model: clock, pointing and target-orbit parameters.

Phase 1 fitted ``(dt, da, dd)``: one clock offset and one two-angle pointing
offset, constant over a six-day campaign, against perfect target orbits.  This
module replaces that with the parameters a real sensor needs.

Time tag
    ``t_true(s) = t_tag + latency + drift * (t_tag - t_ref) + s * (T + dT)``
    where ``s`` is the position within the exposure (0 = shutter open, 1 =
    shutter close for ``tag_convention="start"``), ``T`` the commanded exposure
    and ``dT`` an exposure-duration error.  ``latency`` is the constant
    shutter-to-timestamp offset this work is after.

Measurement
    * ``tracking="rate"``: the camera follows the target.  The target is a point
      at mid-exposure and stars trail at the target's apparent rate.
    * ``tracking="sidereal"``: the camera is inertially fixed during the
      exposure.  Stars are points and the target is a streak whose two
      endpoints (shutter open and close) are measured.
    A frame is *plate-solved* when its stars are usable: always in sidereal
    mode, and in rate mode only if the star trail ``rate * T`` is below
    ``max_star_trail_arcsec``.  A plate-solved frame measures the target
    against the stars in the same image, so camera pointing drops out and the
    per-frame plate-solution error enters as noise common to both endpoints.
    Otherwise the frame depends on the attitude solution: per-frame attitude
    error (common to both endpoints) plus the camera misalignment parameters.

Pointing (frames that are not plate-solved)
    A three-axis small rotation in the nominal camera frame (boresight on the
    target, x axis along the observer velocity).  Roll is included: it moves
    any target that is not exactly on the boresight, for example streak
    endpoints.  Options:
    ``constant``: one rotation for the campaign.
    ``harmonic``: constant + once-per-orbit cos/sin terms in the observer's
    argument of latitude (thermoelastic).
    ``per-pass``: constant + an independent offset per pass, with a prior equal
    to the pass-to-pass stability.  This is the model the pointing-stability
    requirement comes from.

Target orbits
    A constant radial/along-track/cross-track offset per target (or per pass),
    with priors from the orbit product class (:mod:`leo_obs.targets`).

Every frame is reduced once to a 15-column Jacobian in *canonical* parameters
(:data:`CANONICAL`).  Campaign layouts then map canonical columns onto global
parameters, so many configurations can be scored from one geometry build.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from .constants import ARCSEC
from .geometry import aberrate, light_time_solve, tangent_basis, unit
from .orbits import RTNOffsetEphemeris, rtn_basis
from .pointing import _frame_from_boresight

CANONICAL = (
    "latency", "drift", "exposure",
    "w0x", "w0y", "w0z",
    "wcx", "wcy", "wcz",
    "wsx", "wsy", "wsz",
    "dR", "dT", "dN",
)
I_LAT, I_DRIFT, I_EXP = 0, 1, 2
W0 = (3, 4, 5)
WC = (6, 7, 8)
WS = (9, 10, 11)
RTN = (12, 13, 14)
CLOCK_STEP_S = 1.0e-2  # central-difference step; see model.jacobian for why not smaller


# ---------------------------------------------------------------------------
# Sensor
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class SensorModel:
    tracking: str = "rate"               # "rate" or "sidereal"
    exposure_s: float = 0.1
    tag_convention: str = "start"        # time tag marks shutter "start" or "mid"
    sigma_centroid_arcsec: float = 0.2   # per endpoint, per axis
    sigma_plate_arcsec: float = 0.1      # per-frame plate solution, per axis
    sigma_attitude_arcsec: float = 5.0   # per-frame attitude knowledge without stars
    max_star_trail_arcsec: float = 10.0  # longest star trail a plate solve accepts

    def __post_init__(self) -> None:
        if self.tracking not in ("rate", "sidereal"):
            raise ValueError("tracking must be 'rate' or 'sidereal'")
        if self.tag_convention not in ("start", "mid"):
            raise ValueError("tag_convention must be 'start' or 'mid'")
        if self.exposure_s <= 0:
            raise ValueError("exposure must be positive")

    @property
    def streak(self) -> bool:
        return self.tracking == "sidereal"

    def fractions(self) -> tuple[float, ...]:
        base = (0.0, 1.0) if self.streak else (0.5,)
        shift = 0.5 if self.tag_convention == "mid" else 0.0
        return tuple(s - shift for s in base)

    def plate_solvable(self, rate_rad_s: float) -> bool:
        if self.tracking == "sidereal":
            return True
        return rate_rad_s * self.exposure_s <= self.max_star_trail_arcsec * ARCSEC

    def covariance(self, k: int, plate_solved: bool) -> np.ndarray:
        """Measurement covariance, ordering ``[e1_0, e2_0, e1_1, e2_1, ...]``."""
        c = (self.sigma_centroid_arcsec * ARCSEC) ** 2
        common = (self.sigma_plate_arcsec if plate_solved else self.sigma_attitude_arcsec) * ARCSEC
        common = common**2
        cov = np.zeros((2 * k, 2 * k))
        for i in range(k):
            for j in range(k):
                for a in range(2):
                    cov[2 * i + a, 2 * j + a] = common + (c if i == j else 0.0)
        return cov


# ---------------------------------------------------------------------------
# Frames
# ---------------------------------------------------------------------------
@dataclass
class Frame:
    t_tag: float                 # recorded time tag, GPS seconds
    dt_ref: float                # t_tag - t_ref, seconds
    exposure: float
    fractions: np.ndarray        # (k,)
    observer: object
    target: object
    target_id: str
    pass_id: int
    plate_solved: bool
    rate: float                  # apparent target rate, rad/s
    phase: float                 # observer argument of latitude, rad
    camera: np.ndarray           # (3, 3) nominal camera-to-inertial
    basis: np.ndarray            # (2, 3) tangent basis at mid-exposure
    whitener: np.ndarray         # (2k, 2k), inverse Cholesky factor
    meas: np.ndarray             # (k, 3) measured apparent LOS
    cov: np.ndarray = field(repr=False, default=None)


def _arg_latitude(r: np.ndarray, v: np.ndarray) -> float:
    h = np.cross(r, v)
    node = np.cross(np.array([0.0, 0.0, 1.0]), h)
    if np.linalg.norm(node) < 1e-9:
        node = np.array([1.0, 0.0, 0.0])
    node = unit(node)
    return float(np.arctan2(unit(h) @ np.cross(node, r), node @ r))


def _los(observer, target, t: float) -> np.ndarray:
    _, r_t, r_o, v_o = light_time_solve(observer, target, t)
    return aberrate(unit(r_t - r_o), v_o)


def build_frame(
    observer,
    target,
    target_id: str,
    pass_id: int,
    t_tag: float,
    sensor: SensorModel,
    t_ref: float,
) -> Frame:
    """A noise-free frame at zero bias; ``meas`` is the nominal LOS."""
    fr = np.asarray(sensor.fractions(), dtype=float)
    T = sensor.exposure_s
    nominal = np.array([_los(observer, target, t_tag + s * T) for s in fr])
    t_mid = t_tag + (0.5 - (0.5 if sensor.tag_convention == "mid" else 0.0)) * T
    u_mid = _los(observer, target, t_mid)
    r_o, v_o = observer.state(t_mid)
    rate = float(
        np.linalg.norm(_los(observer, target, t_mid + 0.5) - _los(observer, target, t_mid - 0.5))
    )
    plate = sensor.plate_solvable(rate)
    cov = sensor.covariance(len(fr), plate)
    whitener = np.linalg.inv(np.linalg.cholesky(cov))
    e1, e2 = tangent_basis(u_mid)
    return Frame(
        t_tag=float(t_tag),
        dt_ref=float(t_tag - t_ref),
        exposure=T,
        fractions=fr,
        observer=observer,
        target=target,
        target_id=target_id,
        pass_id=int(pass_id),
        plate_solved=plate,
        rate=rate,
        phase=_arg_latitude(r_o, v_o),
        camera=_frame_from_boresight(u_mid, v_o),
        basis=np.vstack((e1, e2)),
        whitener=whitener,
        meas=nominal,
        cov=cov,
    )


def set_plate_solved(frame: Frame, sensor: SensorModel, plate_solved: bool) -> Frame:
    """Override the plate-solve flag (real data says which frames solved)."""
    frame.plate_solved = bool(plate_solved)
    frame.cov = sensor.covariance(len(frame.fractions), frame.plate_solved)
    frame.whitener = np.linalg.inv(np.linalg.cholesky(frame.cov))
    return frame


def build_arc(observer, target, target_id, pass_id, t_centre, arc_s, n_obs, sensor, t_ref):
    times = np.linspace(t_centre - arc_s / 2.0, t_centre + arc_s / 2.0, n_obs)
    return [build_frame(observer, target, target_id, pass_id, t, sensor, t_ref) for t in times]


# ---------------------------------------------------------------------------
# Forward model in canonical parameters
# ---------------------------------------------------------------------------
def _rotation(frame: Frame, p: np.ndarray) -> np.ndarray:
    w = p[3:6] + p[6:9] * np.cos(frame.phase) + p[9:12] * np.sin(frame.phase)
    return frame.camera @ w


def predict(frame: Frame, p: np.ndarray) -> np.ndarray:
    """Predicted apparent LOS ``(k, 3)`` for canonical parameters ``p``."""
    p = np.asarray(p, dtype=float)
    target = frame.target
    if np.any(p[12:15]):
        target = RTNOffsetEphemeris(frame.target, p[12:15])
    omega = None if frame.plate_solved else _rotation(frame, p)
    out = []
    for s in frame.fractions:
        t = frame.t_tag + p[I_LAT] + p[I_DRIFT] * frame.dt_ref + s * (frame.exposure + p[I_EXP])
        u = _los(frame.observer, target, t)
        if omega is not None and np.any(omega):
            u = unit(u + np.cross(omega, u))
        out.append(u)
    return np.array(out)


def residual(frame: Frame, p: np.ndarray) -> np.ndarray:
    """Raw residual ``(2k,)``: measured minus predicted, in the frame basis."""
    d = frame.meas - predict(frame, p)
    return (d @ frame.basis.T).reshape(-1)


def design(frame: Frame, p: np.ndarray | None = None) -> np.ndarray:
    """Raw ``d(residual)/d(canonical)``, shape ``(2k, 15)``.

    Only the clock column is differenced numerically.  Drift and exposure
    columns follow from it by the chain rule; pointing and RTN columns are the
    exact first-order geometric derivatives.
    """
    p = np.zeros(15) if p is None else np.asarray(p, dtype=float)
    k = len(frame.fractions)
    J = np.zeros((2 * k, 15))

    h = CLOCK_STEP_S
    pp, pm = p.copy(), p.copy()
    pp[I_LAT] += h
    pm[I_LAT] -= h
    J[:, I_LAT] = (residual(frame, pp) - residual(frame, pm)) / (2.0 * h)
    J[:, I_DRIFT] = J[:, I_LAT] * frame.dt_ref
    J[:, I_EXP] = J[:, I_LAT] * np.repeat(frame.fractions, 2)

    target = frame.target if not np.any(p[12:15]) else RTNOffsetEphemeris(frame.target, p[12:15])
    harm = (1.0, np.cos(frame.phase), np.sin(frame.phase))
    for i, s in enumerate(frame.fractions):
        t = frame.t_tag + p[I_LAT] + p[I_DRIFT] * frame.dt_ref + s * (frame.exposure + p[I_EXP])
        tau, r_t, r_o, _ = light_time_solve(frame.observer, target, t)
        los = r_t - r_o
        rho = float(np.linalg.norm(los))
        u = los / rho
        proj = np.eye(3) - np.outer(u, u)
        rows = slice(2 * i, 2 * i + 2)
        if not frame.plate_solved:
            for j in range(3):
                d = np.cross(frame.camera[:, j], u)
                col = -(frame.basis @ d)
                for blk, f in zip((W0, WC, WS), harm):
                    J[rows, blk[j]] = col * f
        q = rtn_basis(*frame.target.state(t - tau))
        for m in range(3):
            J[rows, RTN[m]] = -(frame.basis @ (proj @ q[:, m])) / rho
    return J


# ---------------------------------------------------------------------------
# Campaign layout
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class CalibConfig:
    drift: bool = True
    exposure: bool = False
    pointing: str = "constant"               # none | constant | harmonic | per-pass
    pointing_prior_arcsec: float = 60.0      # pre-launch alignment knowledge
    harmonic_prior_arcsec: float = 10.0
    pass_stability_arcsec: float | None = None  # per-pass prior; None = unconstrained
    target_orbits: str = "per-target"        # fixed | per-target | per-pass
    orbit_prior_scale: float = 1.0

    def __post_init__(self) -> None:
        if self.pointing not in ("none", "constant", "harmonic", "per-pass"):
            raise ValueError(f"unknown pointing mode {self.pointing!r}")
        if self.target_orbits not in ("fixed", "per-target", "per-pass"):
            raise ValueError(f"unknown target-orbit mode {self.target_orbits!r}")


@dataclass
class Layout:
    names: list[str]
    prior_sigma: np.ndarray                  # inf = no prior
    pairs: list[list[tuple[int, int]]]       # per frame: (canonical, global)

    @property
    def size(self) -> int:
        return len(self.names)

    def index(self, name: str) -> int:
        return self.names.index(name)


def build_layout(frames: list[Frame], config: CalibConfig, orbit_priors: dict[str, tuple]) -> Layout:
    """Map each frame's canonical columns onto campaign parameters.

    ``orbit_priors`` gives the (R, T, N) prior in metres per ``target_id``.
    """
    names: list[str] = []
    prior: list[float] = []

    def add(name: str, sigma: float | None) -> int:
        names.append(name)
        prior.append(np.inf if sigma is None else float(sigma))
        return len(names) - 1

    g_lat = add("latency", None)
    g_drift = add("drift", None) if config.drift else None
    g_exp = add("exposure", None) if config.exposure else None

    any_bias = any(not f.plate_solved for f in frames)
    g_w0 = g_wc = g_ws = None
    pass_w: dict[int, tuple[int, int, int]] = {}
    if config.pointing != "none" and any_bias:
        g_w0 = tuple(add(f"w0{a}", config.pointing_prior_arcsec * ARCSEC) for a in "xyz")
        if config.pointing == "harmonic":
            g_wc = tuple(add(f"wc{a}", config.harmonic_prior_arcsec * ARCSEC) for a in "xyz")
            g_ws = tuple(add(f"ws{a}", config.harmonic_prior_arcsec * ARCSEC) for a in "xyz")
        if config.pointing == "per-pass":
            stab = None if config.pass_stability_arcsec is None else config.pass_stability_arcsec * ARCSEC
            for pid in sorted({f.pass_id for f in frames if not f.plate_solved}):
                pass_w[pid] = tuple(add(f"wp{pid}{a}", stab) for a in "xyz")

    orbit_idx: dict = {}
    if config.target_orbits != "fixed":
        keys = sorted(
            {f.target_id if config.target_orbits == "per-target" else (f.target_id, f.pass_id) for f in frames},
            key=str,
        )
        for key in keys:
            tid = key if isinstance(key, str) else key[0]
            sig = np.asarray(orbit_priors[tid], dtype=float) * config.orbit_prior_scale
            label = tid if isinstance(key, str) else f"{key[0]}#{key[1]}"
            orbit_idx[key] = tuple(add(f"{c}:{label}", s) for c, s in zip(("dR", "dT", "dN"), sig))

    pairs: list[list[tuple[int, int]]] = []
    for f in frames:
        fp = [(I_LAT, g_lat)]
        if g_drift is not None:
            fp.append((I_DRIFT, g_drift))
        if g_exp is not None:
            fp.append((I_EXP, g_exp))
        if not f.plate_solved and g_w0 is not None:
            fp += list(zip(W0, g_w0))
            if g_wc is not None:
                fp += list(zip(WC, g_wc)) + list(zip(WS, g_ws))
            if f.pass_id in pass_w:
                fp += list(zip(W0, pass_w[f.pass_id]))
        if orbit_idx:
            key = f.target_id if config.target_orbits == "per-target" else (f.target_id, f.pass_id)
            fp += list(zip(RTN, orbit_idx[key]))
        pairs.append(fp)
    return Layout(names, np.asarray(prior, dtype=float), pairs)


def to_canonical(layout: Layout, frame_index: int, theta: np.ndarray) -> np.ndarray:
    p = np.zeros(15)
    for c, g in layout.pairs[frame_index]:
        p[c] += theta[g]
    return p


def _expand(layout: Layout, frame_index: int, Jw: np.ndarray) -> np.ndarray:
    A = np.zeros((Jw.shape[0], layout.size))
    for c, g in layout.pairs[frame_index]:
        A[:, g] += Jw[:, c]
    return A


def information(frames: list[Frame], designs: list[np.ndarray], layout: Layout) -> np.ndarray:
    """Fisher information of the campaign parameters, priors included.

    ``designs`` are the raw canonical Jacobians from :func:`design`.
    """
    F = np.diag(np.where(np.isfinite(layout.prior_sigma), 1.0 / layout.prior_sigma**2, 0.0))
    for i, (f, J) in enumerate(zip(frames, designs)):
        A = _expand(layout, i, f.whitener @ J)
        F += A.T @ A
    return F


def covariance(F: np.ndarray, cond_max: float = 1e14) -> np.ndarray | None:
    """Inverse with diagonal scaling; ``None`` if numerically singular."""
    d = np.diag(F)
    if np.any(d <= 0):
        return None
    s = 1.0 / np.sqrt(d)
    Fs = F * np.outer(s, s)
    if np.linalg.cond(Fs) > cond_max:
        return None
    return np.linalg.inv(Fs) * np.outer(s, s)


# ---------------------------------------------------------------------------
# Estimator
# ---------------------------------------------------------------------------
@dataclass
class FitResult:
    names: list[str]
    theta: np.ndarray
    cov: np.ndarray
    chi2: float
    dof: int
    rms_arcsec: float
    iterations: int

    def sigma(self, name: str) -> float:
        i = self.names.index(name)
        return float(np.sqrt(self.cov[i, i]))

    def value(self, name: str) -> float:
        return float(self.theta[self.names.index(name)])


def fit(frames: list[Frame], layout: Layout, max_iter: int = 15, tol: float = 5e-3) -> FitResult:
    """Gauss-Newton with Gaussian priors (zero prior mean).

    Convergence is tested on the step in units of each parameter's current
    1-sigma, so mixed units (s, s/s, rad, m) do not matter.  Noise-free
    injection recovers every parameter to ~2e-3 sigma (latency to tens of ns).
    Below that the finite-difference clock column makes the step jitter at
    1e-3 sigma, so a tighter tolerance never triggers.
    """
    P = layout.size
    w_prior = np.where(np.isfinite(layout.prior_sigma), 1.0 / layout.prior_sigma**2, 0.0)
    theta = np.zeros(P)
    it = 0
    for it in range(1, max_iter + 1):
        N = np.diag(w_prior.copy())
        b = -w_prior * theta
        for i, f in enumerate(frames):
            p = to_canonical(layout, i, theta)
            A = _expand(layout, i, f.whitener @ design(f, p))
            r = f.whitener @ residual(f, p)
            N += A.T @ A
            b -= A.T @ r
        cov = covariance(N)
        if cov is None:
            raise np.linalg.LinAlgError("normal matrix is singular; add priors or data")
        step = cov @ b
        theta = theta + step
        if np.max(np.abs(step) / np.sqrt(np.diag(cov))) < tol:
            break

    chi2 = 0.0
    raw = []
    for i, f in enumerate(frames):
        r = residual(f, to_canonical(layout, i, theta))
        raw.append(r)
        chi2 += float(np.sum((f.whitener @ r) ** 2))
    raw = np.concatenate(raw)
    dof = len(raw) - P
    return FitResult(
        names=list(layout.names),
        theta=theta,
        cov=cov,
        chi2=chi2,
        dof=dof,
        rms_arcsec=float(np.sqrt(np.mean(raw**2)) / ARCSEC),
        iterations=it,
    )


def inject(frame: Frame, p_true: np.ndarray, rng: np.random.Generator | None) -> Frame:
    """Replace ``frame.meas`` with the LOS for ``p_true`` plus correlated noise."""
    u = predict(frame, p_true)
    if rng is not None:
        n = np.linalg.cholesky(frame.cov) @ rng.standard_normal(2 * len(frame.fractions))
        n = n.reshape(-1, 2)
        u = np.array([unit(ui + ni[0] * frame.basis[0] + ni[1] * frame.basis[1]) for ui, ni in zip(u, n)])
    frame.meas = u
    return frame
