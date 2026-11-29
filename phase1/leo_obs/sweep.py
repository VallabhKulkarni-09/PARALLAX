"""Scenario construction and the Phase 1 observability studies."""

from __future__ import annotations

from dataclasses import dataclass, replace

import numpy as np

from .constants import (
    ARCSEC,
    DEFAULT_CAMPAIGN_DAYS,
    DEFAULT_PASS_DT_S,
    DEFAULT_PASS_R_MAX_M,
    DEFAULT_SIGMA_CENTROID_ARCSEC,
    DEFAULT_TARGET_ALT_KM,
    DEFAULT_TARGET_RAANS_DEG,
    DEG,
    INCLINATION_SETS,
    WGS84_A,
)
from .estimator import fit
from .fisher import Observability, analyse
from .model import Observation, build_observations, predict, residual, sigma_from_arcsec
from .orbits import CircularOrbit, ShiftedEphemeris, find_passes


def _t0() -> float:
    from .frames import gps_from_isot

    return gps_from_isot("2026-01-01T00:00:00")


T0 = _t0()

# Observer: synthetic stand-in at Sentinel-3A's altitude and inclination.
# Real Sentinel-3A SP3 is a drop-in replacement via Sp3Ephemeris.
OBSERVER = CircularOrbit(
    a=WGS84_A + 814.0e3,
    inc=98.65 * DEG,
    raan=0.0,
    arglat0=0.0,
    epoch=T0,
)


def _target(alt_km: float, inc_deg: float, raan_deg: float, arglat_deg: float = 0.0, epoch: float = T0):
    return CircularOrbit(
        a=WGS84_A + alt_km * 1e3,
        inc=inc_deg * DEG,
        raan=raan_deg * DEG,
        arglat0=arglat_deg * DEG,
        epoch=epoch,
    )


@dataclass
class Scenario:
    name: str
    targets: list[tuple[str, CircularOrbit]]
    passes_per_target: int
    arc_s: float
    n_obs: int
    sigma_arcsec: float = DEFAULT_SIGMA_CENTROID_ARCSEC


def default_scenarios(t0: float = T0) -> list[Scenario]:
    starlette = _target(1000.0, 49.8, 40.0, epoch=t0)
    ajisai = _target(1490.0, 50.0, 140.0, epoch=t0)
    midinc = _target(700.0, 70.0, 210.0, epoch=t0)
    polar_a = _target(800.0, 98.6, 80.0, epoch=t0)
    polar_b = _target(820.0, 98.6, 140.0, epoch=t0)
    polar_c = _target(780.0, 98.6, 200.0, epoch=t0)

    return [
        Scenario("1 target, 1 pass, 2 s arc", [("starlette", starlette)], 1, 2.0, 10),
        Scenario("1 target, 1 pass, 60 s arc", [("starlette", starlette)], 1, 60.0, 20),
        Scenario("1 target, 1 pass, 300 s arc", [("starlette", starlette)], 1, 300.0, 40),
        Scenario("1 target, 3 passes, 60 s arc", [("starlette", starlette)], 3, 60.0, 20),
        Scenario(
            "3 targets, 3 passes, mixed incl.",
            [("starlette", starlette), ("midinc", midinc), ("polar", polar_a)],
            3,
            60.0,
            20,
        ),
        Scenario(
            "3 targets, 3 passes, all polar",
            [("polar_a", polar_a), ("polar_b", polar_b), ("polar_c", polar_c)],
            3,
            60.0,
            20,
        ),
        Scenario(
            "5 targets, 5 passes, mixed incl.",
            [
                ("starlette", starlette),
                ("ajisai", ajisai),
                ("midinc", midinc),
                ("polar_a", polar_a),
                ("polar_b", polar_b),
            ],
            5,
            60.0,
            20,
        ),
    ]


def _observations_for(
    scenario: Scenario,
    observer,
    t0: float,
    days: float,
    r_max: float,
    sigma: float,
    injected,
    rng,
    truth_observer,
    skip_out_of_coverage: bool = False,
    spread_passes: bool = False,
) -> tuple[list[Observation], list[float]]:
    observations: list[Observation] = []
    vrels: list[float] = []

    for tid, tgt in scenario.targets:
        passes = find_passes(
            observer,
            tgt,
            t0,
            t0 + days * 86400.0,
            dt=DEFAULT_PASS_DT_S,
            r_max=r_max,
            n_passes=scenario.passes_per_target,
            spread=spread_passes,
        )
        for t_min, _ in passes:
            times = np.linspace(
                t_min - scenario.arc_s / 2.0,
                t_min + scenario.arc_s / 2.0,
                scenario.n_obs,
            )
            try:
                batch = build_observations(
                    observer,
                    tgt,
                    times,
                    sigma,
                    injected=injected,
                    rng=rng,
                    target_id=tid,
                    truth_observer=truth_observer,
                )
            except ValueError as exc:
                if skip_out_of_coverage and "outside orbit coverage" in str(exc):
                    continue
                raise
            observations.extend(batch)
            for t in times:
                _, v_o = observer.state(float(t))
                _, v_t = tgt.state(float(t))
                vrels.append(float(np.linalg.norm(v_t - v_o)))

    return observations, vrels


def build_scenario(
    scenario: Scenario,
    observer=OBSERVER,
    t0: float = T0,
    days: float = DEFAULT_CAMPAIGN_DAYS,
    r_max: float = DEFAULT_PASS_R_MAX_M,
    skip_out_of_coverage: bool = False,
    spread_passes: bool = False,
) -> tuple[list[Observation], list[float]]:
    return _observations_for(
        scenario,
        observer,
        t0,
        days,
        r_max,
        sigma_from_arcsec(scenario.sigma_arcsec),
        None,
        None,
        None,
        skip_out_of_coverage,
        spread_passes,
    )


@dataclass
class Row:
    scenario: str
    n_obs: int
    n_targets: int
    n_passes: int
    mean_vrel_kms: float
    rank: int
    kappa_raw: float
    kappa_scaled: float
    max_corr: float
    crlb_dt_ms: float
    crlb_pointing_arcsec: float


def summarise(scenario: Scenario, observability: Observability, vrels: list[float], n_obs: int) -> Row:
    return Row(
        scenario=scenario.name,
        n_obs=n_obs,
        n_targets=len(scenario.targets),
        n_passes=scenario.passes_per_target * len(scenario.targets),
        mean_vrel_kms=float(np.mean(vrels) / 1e3) if vrels else float("nan"),
        rank=observability.rank,
        kappa_raw=observability.kappa_raw,
        kappa_scaled=observability.kappa_scaled,
        max_corr=observability.max_timing_pointing_correlation,
        crlb_dt_ms=observability.crlb_dt_ms,
        crlb_pointing_arcsec=observability.crlb_pointing_arcsec,
    )


def run_sweep(
    scenarios=None,
    observer=OBSERVER,
    t0: float = T0,
    days: float = DEFAULT_CAMPAIGN_DAYS,
    r_max: float = DEFAULT_PASS_R_MAX_M,
    skip_out_of_coverage: bool = False,
    spread_passes: bool = False,
) -> list[Row]:
    rows: list[Row] = []
    for sc in scenarios or default_scenarios(t0):
        obs, vrels = build_scenario(
            sc,
            observer=observer,
            t0=t0,
            days=days,
            r_max=r_max,
            skip_out_of_coverage=skip_out_of_coverage,
            spread_passes=spread_passes,
        )
        if not obs:
            continue
        rows.append(summarise(sc, analyse(obs), vrels, len(obs)))
    return rows


def noise_study(
    scenario: Scenario,
    sigmas_arcsec: tuple[float, ...] = (0.1, 0.2, 0.5),
) -> list[tuple[float, float, float]]:
    out = []
    for s in sigmas_arcsec:
        sc = Scenario(
            scenario.name,
            scenario.targets,
            scenario.passes_per_target,
            scenario.arc_s,
            scenario.n_obs,
            s,
        )
        obs, _ = build_scenario(sc)
        ob = analyse(obs)
        out.append((s, ob.crlb_dt_ms, ob.crlb_pointing_arcsec))
    return out


def inclination_study(
    passes: int = 3,
    arc_s: float = 60.0,
    n_obs: int = 20,
    sigma_arcsec: float = DEFAULT_SIGMA_CENTROID_ARCSEC,
    spread_passes: bool = False,
) -> list[tuple[str, float, int, float, float]]:
    """Vary inclination only: same altitude, same RAAN pattern."""
    return _geometry_study(
        INCLINATION_SETS, passes, arc_s, n_obs, sigma_arcsec, spread_passes
    )


def pass_sampling_study(
    observer=OBSERVER,
    t0: float = T0,
    days: float = DEFAULT_CAMPAIGN_DAYS,
    passes: int = 3,
    arc_s: float = 60.0,
    n_obs: int = 20,
    skip_out_of_coverage: bool = False,
) -> list[tuple[str, float, float, int]]:
    """Compare clustered first-N passes with passes spread across the window.

    The synthetic sweep's default uses the first N passes of a repeating orbit.
    Those passes occur at nearly the same relative phase, so the timing
    signature is nearly fixed across them.  Spreading the passes over the
    window samples many relative phases.  This study reports both for the same
    scenarios, so the effect of pass selection is visible rather than confounded
    with geometry.

    Returns ``(label, max_corr_first, max_corr_spread, n_obs)``.
    """
    inc_sets = INCLINATION_SETS
    scenarios: list[tuple[str, Scenario]] = []
    defaults = default_scenarios(t0)
    for sc in defaults:
        if sc.name == "3 targets, 3 passes, mixed incl.":
            scenarios.append(("mixed incl. (default)", sc))
        elif sc.name == "3 targets, 3 passes, all polar":
            scenarios.append(("all polar (default)", sc))
    scenarios += [
        (
            f"controlled {label}",
            Scenario(
                f"controlled {label}",
                [
                    (f"t{k}", _target(DEFAULT_TARGET_ALT_KM, inc, DEFAULT_TARGET_RAANS_DEG[k], epoch=t0))
                    for k, inc in enumerate(incs)
                ],
                passes,
                arc_s,
                n_obs,
            ),
        )
        for label, incs in inc_sets
    ]

    rows = []
    for label, sc in scenarios:
        first, _ = build_scenario(
            sc, observer=observer, t0=t0, days=days,
            skip_out_of_coverage=skip_out_of_coverage,
            spread_passes=False,
        )
        spread, _ = build_scenario(
            sc, observer=observer, t0=t0, days=days,
            skip_out_of_coverage=skip_out_of_coverage,
            spread_passes=True,
        )
        rows.append(
            (
                label,
                analyse(first).max_timing_pointing_correlation,
                analyse(spread).max_timing_pointing_correlation,
                len(spread),
            )
        )
    return rows


def raan_study(
    passes: int = 3,
    arc_s: float = 60.0,
    n_obs: int = 20,
    sigma_arcsec: float = DEFAULT_SIGMA_CENTROID_ARCSEC,
) -> list[tuple[str, float, int, float, float]]:
    """Vary RAAN only, at fixed inclination and altitude.

    This separates two readings of the mechanism: is it inclination
    specifically, or node diversity alone at fixed inclination?  For a polar
    orbit, a node change rotates the plane by roughly the node change, so RAAN
    diversity should be nearly as effective as inclination diversity.  For a
    low-inclination orbit the same node change rotates the plane only by
    ``dOmega * sin(i)``, so it should be much weaker.
    """
    cases = [
        ("inc 98.6, RAAN 40/40/40", 98.6, [40.0, 40.0, 40.0]),
        ("inc 98.6, RAAN 40/70/100", 98.6, [40.0, 70.0, 100.0]),
        ("inc 98.6, RAAN 40/130/220", 98.6, [40.0, 130.0, 220.0]),
        ("inc 50.0, RAAN 40/130/220", 50.0, [40.0, 130.0, 220.0]),
    ]

    rows = []
    for label, inc, raans in cases:
        targets = []
        for k, raan in enumerate(raans):
            targets.append(
                (f"t{k}", _target(DEFAULT_TARGET_ALT_KM, inc, raan, epoch=T0))
            )
        sc = Scenario(label, targets, passes, arc_s, n_obs, sigma_arcsec)
        obs, vrels = build_scenario(sc)
        ob = analyse(obs)
        rows.append(
            (
                label,
                float(np.mean(vrels) / 1e3),
                ob.rank,
                ob.kappa_scaled,
                ob.max_timing_pointing_correlation,
            )
        )
    return rows


def _geometry_study(
    inc_sets,
    passes: int,
    arc_s: float,
    n_obs: int,
    sigma_arcsec: float,
    spread_passes: bool = False,
) -> list[tuple[str, float, int, float, float]]:
    rows = []
    for label, incs in inc_sets:
        targets = []
        for k, inc in enumerate(incs):
            targets.append(
                (f"t{k}", _target(DEFAULT_TARGET_ALT_KM, inc, DEFAULT_TARGET_RAANS_DEG[k], epoch=T0))
            )
        sc = Scenario(label, targets, passes, arc_s, n_obs, sigma_arcsec)
        obs, vrels = build_scenario(sc, spread_passes=spread_passes)
        ob = analyse(obs)
        rows.append(
            (
                label,
                float(np.mean(vrels) / 1e3),
                ob.rank,
                ob.kappa_scaled,
                ob.max_timing_pointing_correlation,
            )
        )
    return rows


def observer_raan_study(
    observer_alt_km: float = 814.0,
    observer_inc_deg: float = 98.65,
    raans_deg: tuple[float, ...] = (0.0, 30.0, 60.0, 90.0, 120.0, 150.0),
    passes: int = 3,
    arc_s: float = 60.0,
    n_obs: int = 20,
    days: float = 10.0,
) -> list[tuple[str, list[float], float, float, float]]:
    """Sample the observer's node to expose configuration dependence.

    The headline inclination study fixes the observer at RAAN 0 and varies the
    *targets*.  That answers "does target inclination diversity help?" but not
    "is the answer stable across campaign geometries?".  This study rotates the
    observer's node while holding the target set fixed, and reports the spread.

    All targets use the same altitude (800 km) so the only target variable is
    inclination.  Returns ``(label, values, median, min, max)`` where ``values``
    is one ``max_corr`` per observer RAAN.
    """
    cases = [
        ("all 98.6", [(98.6, 80.0), (98.6, 140.0), (98.6, 200.0)]),
        ("98.6 / 85 / 70", [(98.6, 40.0), (85.0, 100.0), (70.0, 160.0)]),
        ("98.6 / 70 / 50", [(98.6, 40.0), (70.0, 100.0), (50.0, 160.0)]),
        ("98.6 / 60 / 20", [(98.6, 40.0), (60.0, 100.0), (20.0, 160.0)]),
        ("mixed 49.8/70/98.6", [(49.8, 40.0), (70.0, 210.0), (98.6, 80.0)]),
    ]

    rows = []
    for label, specs in cases:
        scenario = Scenario(
            label,
            [
                (f"t{k}", _target(DEFAULT_TARGET_ALT_KM, inc, raan, epoch=T0))
                for k, (inc, raan) in enumerate(specs)
            ],
            passes,
            arc_s,
            n_obs,
        )
        values = []
        for raan in raans_deg:
            obs_ephem = CircularOrbit(
                a=WGS84_A + observer_alt_km * 1e3,
                inc=observer_inc_deg * DEG,
                raan=raan * DEG,
                arglat0=0.0,
                epoch=T0,
            )
            obs, _ = build_scenario(
                scenario, observer=obs_ephem, t0=T0, days=days
            )
            values.append(analyse(obs).max_timing_pointing_correlation)
        rows.append(
            (
                label,
                values,
                float(np.median(values)),
                float(np.min(values)),
                float(np.max(values)),
            )
        )
    return rows


def real_observer_inclination_study(
    observer,
    t0: float,
    days: float,
    alt_km: float = DEFAULT_TARGET_ALT_KM,
    passes: int = 3,
    arc_s: float = 60.0,
    n_obs: int = 20,
    spread_passes: bool = True,
) -> list[tuple[str, int, float]]:
    """Controlled inclination study for a real observer.

    Every target is placed at ``alt_km`` so only inclination varies; RAANs are
    fixed at 40/100/160 for all cases, matching ``inclination_study``.  Without
    the altitude control the default "mixed" set conflates inclination with
    altitude and RAAN, which is exactly the confound the real-observer run must
    avoid.  Returns ``(label, n_observations, max_corr)``.
    """
    cases = INCLINATION_SETS

    rows = []
    for label, incs in cases:
        scenario = Scenario(
            label,
            [
                (f"t{k}", _target(alt_km, inc, DEFAULT_TARGET_RAANS_DEG[k], epoch=t0))
                for k, inc in enumerate(incs)
            ],
            passes,
            arc_s,
            n_obs,
        )
        obs, _ = build_scenario(
            scenario, observer=observer, t0=t0, days=days,
            skip_out_of_coverage=True, spread_passes=spread_passes,
        )
        rows.append(
            (label, len(obs), analyse(obs).max_timing_pointing_correlation)
        )
    return rows


def _nominal_observations(
    scenario: Scenario,
    observer=OBSERVER,
) -> list[Observation]:
    """Build the pass geometry once, with no injected offset or noise."""
    sigma = sigma_from_arcsec(scenario.sigma_arcsec)
    observations, _ = _observations_for(
        scenario, observer, T0, DEFAULT_CAMPAIGN_DAYS, DEFAULT_PASS_R_MAX_M, sigma, None, None, None
    )
    return observations


def _shift_observations(
    nominal: list[Observation],
    observer,
    offset,
) -> list[Observation]:
    """Recompute ``u_obs`` for a shifted truth observer, reusing the geometry.

    The pass times, tangent frames and nominal observer are unchanged by the
    offset, so only the line of sight needs recomputing.  This is exactly what
    ``build_observation(..., truth_observer=...)`` does, but without repeating
    the expensive pass search for every direction.
    """
    truth = ShiftedEphemeris(observer, offset)
    shifted = []
    for ob in nominal:
        truth_obs = replace(ob, observer=truth)
        u = predict(truth_obs, np.zeros(3))
        shifted.append(replace(ob, u_obs=u))
    return shifted


def own_position_study(
    scenario: Scenario,
    offsets_m: tuple[float, ...] = (0.0, 1.0, 5.0, 10.0),
    direction: tuple[float, float, float] = (1.0, 1.0, 1.0),
    observer=OBSERVER,
    nominal: list[Observation] | None = None,
) -> list[tuple[float, float, float, float]]:
    """Inject a constant observer position offset; report the induced bias.

    Returns ``(offset_m, dt_bias_ms, pointing_bias_arcsec, residual_rms_arcsec)``.
    The estimator is given the nominal observer, so whatever it cannot absorb
    into ``(dt, da, dd)`` remains in the residual.  ``nominal`` lets a caller
    reuse one pass search across many directions.
    """
    d = np.asarray(direction, dtype=float)
    d = d / np.linalg.norm(d)
    if nominal is None:
        nominal = _nominal_observations(scenario, observer)

    rows = []
    for mag in offsets_m:
        obs = _shift_observations(nominal, observer, mag * d)
        x_hat, _, _ = fit(obs)
        r = np.concatenate([residual(ob, x_hat) for ob in obs])
        rms = float(np.sqrt(np.mean(r**2)))
        rows.append(
            (
                float(mag),
                float(x_hat[0] * 1e3),
                float(np.hypot(x_hat[1], x_hat[2]) / ARCSEC),
                float(rms / ARCSEC),
            )
        )
    return rows


@dataclass
class OwnPositionSensitivity:
    """Linear map from a small observer offset to the fitted bias.

    ``matrix`` has rows ``(dt [s], da [rad], dd [rad])`` and columns
    ``(x, y, z)``, per metre of offset.  The map is deterministic (no centroid
    noise) and linear for the offsets of interest, so the response to any unit
    direction is ``matrix @ u``.
    """

    matrix: np.ndarray
    max_timing_ms_per_m: float
    timing_direction: np.ndarray
    pointing_singular_arcsec_per_m: np.ndarray
    pointing_direction: np.ndarray


def own_position_sensitivity(
    scenario: Scenario,
    observer=OBSERVER,
    step_m: float = 1.0,
    nominal: list[Observation] | None = None,
) -> OwnPositionSensitivity:
    """Compute the 3x3 offset-to-bias sensitivity and its worst cases.

    Three fits along the GCRS axes give the columns of the map.  The worst-case
    timing bias over all unit directions is the norm of the timing row; the
    worst-case pointing bias is the largest singular value of the pointing
    block.  This turns a single-direction test into a statement about arbitrary
    offset directions.
    """
    if nominal is None:
        nominal = _nominal_observations(scenario, observer)

    matrix = np.zeros((3, 3))
    for j in range(3):
        d = np.zeros(3)
        d[j] = step_m
        obs = _shift_observations(nominal, observer, d)
        matrix[:, j] = fit(obs)[0] / step_m

    timing_row = matrix[0]
    timing_norm = float(np.linalg.norm(timing_row))
    timing_direction = timing_row / timing_norm if timing_norm > 0 else np.zeros(3)

    _, singular, vt = np.linalg.svd(matrix[1:, :])
    return OwnPositionSensitivity(
        matrix=matrix,
        max_timing_ms_per_m=timing_norm * 1e3,
        timing_direction=timing_direction,
        pointing_singular_arcsec_per_m=singular / ARCSEC,
        pointing_direction=vt[0],
    )


def own_position_direction_study(
    scenario: Scenario,
    magnitude_m: float = 5.0,
    directions: dict[str, tuple[float, float, float]] | None = None,
) -> list[tuple[str, float, float, float]]:
    """Sweep the offset direction at a fixed magnitude.

    Returns ``(label, dt_bias_ms, pointing_bias_arcsec, residual_rms_arcsec)``.
    The residual is reported because it is *not* a simple function of the
    pointing bias: an offset the fit can absorb as pointing leaves a small
    residual even when that pointing bias is large.
    """
    if directions is None:
        directions = {
            "+x": (1.0, 0.0, 0.0),
            "-x": (-1.0, 0.0, 0.0),
            "+y": (0.0, 1.0, 0.0),
            "-y": (0.0, -1.0, 0.0),
            "+z": (0.0, 0.0, 1.0),
            "-z": (0.0, 0.0, -1.0),
            "(1,1,1)": (1.0, 1.0, 1.0),
            "(1,-1,1)": (1.0, -1.0, 1.0),
        }

    rows = []
    nominal = _nominal_observations(scenario)
    for label, d in directions.items():
        row = own_position_study(
            scenario, offsets_m=(magnitude_m,), direction=d, nominal=nominal
        )[0]
        rows.append((label, row[1], row[2], row[3]))
    return rows


def injection_recovery(
    scenario: Scenario,
    injected: np.ndarray,
    seed: int = 12345,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Inject a bias, fit, and return ``(injected, recovered, crlb)``."""
    sigma = sigma_from_arcsec(scenario.sigma_arcsec)
    rng = np.random.default_rng(seed)
    observations, _ = _observations_for(
        scenario, OBSERVER, T0, DEFAULT_CAMPAIGN_DAYS, DEFAULT_PASS_R_MAX_M, sigma, np.asarray(injected, float), rng, None
    )
    x_hat, _, _ = fit(observations)
    ob = analyse(observations)
    crlb = ob.crlb if ob.crlb is not None else np.full(3, np.nan)
    return np.asarray(injected, dtype=float), x_hat, crlb
