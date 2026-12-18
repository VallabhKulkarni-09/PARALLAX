#!/usr/bin/env python3
"""Ground-telescope validation of the latency calibration against SLR targets.

A GPS-timed camera on a ground telescope observes laser-ranging satellites.
Plate solving against Gaia gives astrometric RA/Dec per frame; laser ranging
gives the reference orbit.  The fitted time-tag latency can then be checked
against an independent measurement of the camera's latency (for example, an
LED pulse on the 1PPS line).  The math is the same as for a space sensor.

Two subcommands share one file format (``leo_obs.obsfile``):

``simulate``  writes a synthetic observation file with a known latency, drift,
              exposure error and target-orbit offset.  This exercises the
              whole pipeline, including the annual-aberration conversion.
``fit``       reads an observation file (simulated or real), fits latency,
              drift, exposure error and target RTN offsets, and writes a
              report.  If the file has a ``truth`` line the report compares
              against it.

    python tools/ground_validation.py simulate --site graz \\
        --cpf ../campaign_data/slr/lageos1_cpf_261028_30101.dgf \\
              ../campaign_data/slr/starlette_cpf_261028_30101.dgf \\
        --out results/calibration/ground_sim_obs.csv
    python tools/ground_validation.py fit --site graz \\
        --cpf ../campaign_data/slr/lageos1_cpf_261028_30101.dgf \\
              ../campaign_data/slr/starlette_cpf_261028_30101.dgf \\
        --obs results/calibration/ground_sim_obs.csv \\
        --out results/calibration/ground_validation.md
"""

from __future__ import annotations

import argparse
import os
import sys
from dataclasses import replace

import numpy as np
from astropy.time import Time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from leo_obs import calib as C  # noqa: E402
from leo_obs.astrometry import (  # noqa: E402
    apparent_to_astrometric,
    astrometric_to_apparent,
    earth_barycentric_velocity,
    radec_to_unit,
    unit_to_radec,
)
from leo_obs.constants import ARCSEC  # noqa: E402
from leo_obs.cpf import parse_cpf  # noqa: E402
from leo_obs.ground import SITES, GroundSite  # noqa: E402
from leo_obs.interp import LagrangeEphemeris  # noqa: E402
from leo_obs.obsfile import ObsRow, read_obs, write_obs  # noqa: E402
from leo_obs.orbits import read_orbit_text  # noqa: E402
from leo_obs.provenance import header  # noqa: E402
from leo_obs.targets import ORBIT_PRIORS_M  # noqa: E402
from leo_obs.visibility import VisibilityMask, visible_arcs  # noqa: E402


def site_from_arg(text: str) -> GroundSite:
    if text in SITES:
        return SITES[text]
    try:
        lat, lon, h = (float(v) for v in text.split(","))
    except ValueError:
        raise SystemExit(f"--site must be one of {sorted(SITES)} or 'lat,lon,height_m'")
    return GroundSite("custom", lat, lon, h)


def load_targets(paths: list[str]) -> dict[str, LagrangeEphemeris]:
    out = {}
    for p in paths:
        hdr, data = parse_cpf(read_orbit_text(p))
        out[hdr.target] = LagrangeEphemeris(data)
    return out


def ground_mask() -> VisibilityMask:
    return VisibilityMask(min_elevation_deg=20.0, max_sun_elevation_deg=-12.0,
                          sun_exclusion_deg=40.0, max_rate_deg_s=1.0)


def total_velocity(site_eph, times: np.ndarray) -> np.ndarray:
    """Observer barycentric velocity: Earth's BCRS velocity + site GCRS velocity."""
    v_earth = earth_barycentric_velocity(times)
    v_site = np.array([site_eph.state(float(t))[1] for t in times])
    return v_earth + v_site


# ---------------------------------------------------------------------------
def simulate(args) -> None:
    site = site_from_arg(args.site)
    targets = load_targets(args.cpf)
    t0 = max(float(e.t[0]) for e in targets.values()) + 600.0
    t1 = min(min(float(e.t[-1]) for e in targets.values()) - 600.0, t0 + args.days * 86400.0)
    site_eph = site.ephemeris(t0 - 3600.0, t1 + 3600.0)
    sensor = C.SensorModel(args.tracking, exposure_s=args.exposure, sigma_centroid_arcsec=args.sigma_centroid,
                           sigma_plate_arcsec=args.sigma_plate)
    t_ref = 0.5 * (t0 + t1)
    rng = np.random.default_rng(args.seed)

    truth_rtn = {name: rng.normal(0.0, ORBIT_PRIORS_M[args.orbit_truth_class]) for name in targets}
    rows: list[ObsRow] = []
    frame_id = pass_id = 0
    for name, eph in targets.items():
        arcs = visible_arcs(site_eph, eph, t0, t1, args.arc_s, ground_mask())
        if not arcs:
            print(f"{name}: no visible arcs at {site.name}")
            continue
        pick = np.unique(np.linspace(0, len(arcs) - 1, min(args.arcs_per_target, len(arcs))).astype(int))
        for k in pick:
            frames = C.build_arc(site_eph, eph, name, pass_id, arcs[k][0], args.arc_s, args.n_obs, sensor, t_ref)
            for f in frames:
                p = np.zeros(15)
                p[C.I_LAT], p[C.I_DRIFT] = args.latency, args.drift
                p[C.I_EXP] = args.exposure_error if sensor.streak else 0.0
                p[12:15] = truth_rtn[name]
                C.inject(f, p, rng)
                t_end = f.t_tag + f.fractions * f.exposure
                v_tot = total_velocity(site_eph, t_end)
                radec = []
                for u, v in zip(f.meas, v_tot):
                    ra, dec = unit_to_radec(apparent_to_astrometric(u, v))
                    radec.append((float(ra[0]), float(dec[0])))
                tt = Time(f.t_tag, format="gps").utc
                tt.precision = 6          # microseconds; the default (ms) would add tag error
                iso = tt.isot
                rows.append(ObsRow(frame_id, pass_id, name, iso, f.exposure, f.plate_solved, radec))
                frame_id += 1
            pass_id += 1
        print(f"{name}: {len(arcs)} visible arcs, {len(pick)} used", flush=True)

    meta = {"site": f"{site.name} {site.lat_deg} {site.lon_deg} {site.height_m}",
            "tracking": sensor.tracking, "tag_convention": sensor.tag_convention,
            "sigma_centroid_arcsec": sensor.sigma_centroid_arcsec,
            "sigma_plate_arcsec": sensor.sigma_plate_arcsec,
            "sigma_attitude_arcsec": sensor.sigma_attitude_arcsec,
            "source": f"simulated, seed {args.seed}, orbit truth class {args.orbit_truth_class}"}
    truth = {"latency": args.latency, "drift": args.drift,
             "exposure": args.exposure_error if sensor.streak else 0.0}
    for name, rtn in truth_rtn.items():
        for c, v in zip(("dR", "dT", "dN"), rtn):
            truth[f"{c}:{name}"] = float(v)
    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    write_obs(args.out, meta, rows, truth)
    print(f"wrote {len(rows)} frames to {args.out}")


# ---------------------------------------------------------------------------
def build_frames(obsfile, site_eph, targets, convert: bool):
    meta = obsfile.meta
    base = C.SensorModel(meta.get("tracking", "sidereal"),
                         tag_convention=meta.get("tag_convention", "start"),
                         sigma_centroid_arcsec=float(meta.get("sigma_centroid_arcsec", 0.5)),
                         sigma_plate_arcsec=float(meta.get("sigma_plate_arcsec", 0.1)),
                         sigma_attitude_arcsec=float(meta.get("sigma_attitude_arcsec", 5.0)))
    tags = obsfile.t_tag_gps()
    t_ref = float(np.mean(tags))
    frames = []
    for row, t_tag in zip(obsfile.rows, tags):
        if row.target not in targets:
            raise SystemExit(f"no reference orbit for target {row.target!r}")
        sensor = replace(base, exposure_s=row.exposure_s)
        if len(row.radec) != len(sensor.fractions()):
            raise SystemExit(f"frame {row.frame}: {len(row.radec)} positions for {sensor.tracking} tracking")
        f = C.build_frame(site_eph, targets[row.target], row.target, row.pass_id, float(t_tag), sensor, t_ref)
        C.set_plate_solved(f, sensor, row.plate_solved)
        s = radec_to_unit([r[0] for r in row.radec], [r[1] for r in row.radec])
        if convert:
            v_tot = total_velocity(site_eph, f.t_tag + f.fractions * f.exposure)
            s = np.array([astrometric_to_apparent(si, vi) for si, vi in zip(s, v_tot)])
        f.meas = np.atleast_2d(s)
        frames.append(f)
    return frames, base


def fit_cmd(args) -> None:
    site = site_from_arg(args.site)
    targets = load_targets(args.cpf)
    obsfile = read_obs(args.obs)
    tags = obsfile.t_tag_gps()
    site_eph = site.ephemeris(float(tags.min()) - 3600.0, float(tags.max()) + 3600.0)

    frames, sensor = build_frames(obsfile, site_eph, targets, convert=True)
    priors = {name: ORBIT_PRIORS_M[args.orbit_class] for name in targets}
    config = C.CalibConfig(
        drift=not args.no_drift,
        exposure=sensor.streak,
        pointing="constant" if any(not f.plate_solved for f in frames) else "none",
        target_orbits="per-target",
    )
    layout = C.build_layout(frames, config, priors)
    res = C.fit(frames, layout)

    raw_frames, _ = build_frames(obsfile, site_eph, targets, convert=False)
    raw = C.fit(raw_frames, layout)

    truth = obsfile.truth
    units = {"latency": (1e3, "ms"), "drift": (1e9, "ns/s"), "exposure": (1e3, "ms")}

    def fmt(name, value):
        if name in units:
            k, u = units[name]
            return f"{value * k:.4f} {u}"
        if name.startswith("w"):
            return f"{value / ARCSEC:.3f}″"
        return f"{value:.4f} m"

    lines = header("tools/ground_validation.py fit", {
        "site": f"{site.name} ({site.lat_deg}, {site.lon_deg}, {site.height_m} m)",
        "observations": os.path.basename(args.obs), "frames": len(frames),
        "passes": len({f.pass_id for f in frames}), "targets": ", ".join(sorted({f.target_id for f in frames})),
        "orbit_prior_class": args.orbit_class, "config": config,
        "file_meta": obsfile.meta.get("source", "real"),
    }, [args.obs] + list(args.cpf))
    lines += [
        "# Ground-telescope latency calibration", "",
        f"{len(frames)} frames in {len({f.pass_id for f in frames})} passes of "
        f"{', '.join(sorted({f.target_id for f in frames}))}, observed from {site.name}. "
        f"Tracking: {sensor.tracking}; time tag marks shutter {sensor.tag_convention}.", "",
        f"Fit: {res.iterations} iterations, χ²/dof = {res.chi2 / res.dof:.3f} (dof {res.dof}), "
        f"residual RMS {res.rms_arcsec:.3f}″.", "",
        "| parameter | estimate | 1σ |" + (" truth | (est − truth)/σ |" if truth else ""),
        "|---|---|---|" + ("---|---|" if truth else ""),
    ]
    zs = []
    for i, name in enumerate(res.names):
        row = f"| {name} | {fmt(name, res.theta[i])} | {fmt(name, np.sqrt(res.cov[i, i]))} |"
        if truth:
            if name in truth:
                z = (res.theta[i] - truth[name]) / np.sqrt(res.cov[i, i])
                zs.append(z)
                row += f" {fmt(name, truth[name])} | {z:+.2f} |"
            else:
                row += " — | — |"
        lines.append(row)
    lines.append("")
    if truth:
        worst = float(np.max(np.abs(zs)))
        lines += [f"Largest |estimate − truth| is {worst:.2f}σ across {len(zs)} parameters: "
                  f"**{'consistent' if worst < 3.5 else 'INCONSISTENT'}** with the stated uncertainties.", ""]
    lines += [
        "## Aberration check", "",
        "Plate-solved RA/Dec carry no stellar aberration. Fitting them as if they were model-apparent directions "
        "(skipping `astrometric_to_apparent`) gives:", "",
        f"- residual RMS {raw.rms_arcsec:.2f}″ (vs {res.rms_arcsec:.3f}″), χ²/dof {raw.chi2 / raw.dof:.1f}",
        f"- latency {raw.value('latency') * 1e3:.3f} ms (vs {res.value('latency') * 1e3:.3f} ms)", "",
        "The ~20″ annual-aberration offset cannot be absorbed by a time shift, so it shows up as a misfit and a "
        "biased latency. A real reduction must apply the conversion.", "",
        "## What this does and does not show", "",
        "- With a simulated file it checks the pipeline end to end: file format, UTC tags, aberration conversion, "
        "plate-solved noise model, joint fit with target-orbit offsets, and the covariance.",
        "- With a real file the latency estimate is only as good as the reference orbit (the orbit prior class "
        "above). Use a post-fit laser-ranging orbit, not a CPF prediction, and compare against a lab latency "
        "measurement of the camera.", "",
    ]
    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    with open(args.out, "w") as fh:
        fh.write("\n".join(lines))
    print("\n".join(lines[lines.index("# Ground-telescope latency calibration"):]))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("simulate")
    s.add_argument("--site", default="graz")
    s.add_argument("--cpf", nargs="+", required=True)
    s.add_argument("--days", type=float, default=3.0)
    s.add_argument("--arcs-per-target", type=int, default=4)
    s.add_argument("--arc-s", type=float, default=120.0)
    s.add_argument("--n-obs", type=int, default=30)
    s.add_argument("--tracking", choices=("rate", "sidereal"), default="sidereal")
    s.add_argument("--exposure", type=float, default=0.5)
    s.add_argument("--sigma-centroid", type=float, default=0.5)
    s.add_argument("--sigma-plate", type=float, default=0.1)
    s.add_argument("--latency", type=float, default=0.0125)
    s.add_argument("--drift", type=float, default=3e-9)
    s.add_argument("--exposure-error", type=float, default=8e-4)
    s.add_argument("--orbit-truth-class", default="slr-precise", choices=sorted(ORBIT_PRIORS_M))
    s.add_argument("--seed", type=int, default=7)
    s.add_argument("--out", required=True)

    f = sub.add_parser("fit")
    f.add_argument("--site", default="graz")
    f.add_argument("--cpf", nargs="+", required=True)
    f.add_argument("--obs", required=True)
    f.add_argument("--orbit-class", default="slr-precise", choices=sorted(ORBIT_PRIORS_M))
    f.add_argument("--no-drift", action="store_true")
    f.add_argument("--out", required=True)

    args = ap.parse_args()
    simulate(args) if args.cmd == "simulate" else fit_cmd(args)


if __name__ == "__main__":
    main()
