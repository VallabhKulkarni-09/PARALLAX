#!/usr/bin/env python3
"""Clock-latency calibration with realistic sensor, pointing and target models.

Observer: Sentinel-3A precise orbit.  Targets: real precise orbits for LEO
(CryoSat-2, Swarm-A/B), laser-ranging satellites (ILRS CPF) and GPS (IGS).
Every arc passes the observability mask in ``leo_obs.visibility``.

Each campaign is 3 targets x 3 arcs (60 s, 20 frames each), drawn at random
from the visible arcs with fixed seeds; every row of a table uses the same
draws, so rows are paired comparisons.  The headline number is the 1-sigma
uncertainty of the constant time-tag latency after every other parameter
(drift, exposure error, pointing, target orbits) has been estimated alongside
it.  It is a Cramer-Rao bound for the stated model, not a demonstrated
accuracy.

    python tools/calibration_study.py --observer ../campaign_data --sat S3A \\
        --leo ../campaign_data/track_b --slr ../campaign_data/slr \\
        --gnss ../campaign_data/gnss
"""

from __future__ import annotations

import argparse
import glob
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from leo_obs import calib as C  # noqa: E402
from leo_obs.orbits import Sp3Ephemeris, load_orbit_series  # noqa: E402
from leo_obs.provenance import header  # noqa: E402
from leo_obs.targets import (  # noqa: E402
    ORBIT_PRIORS_M,
    cached,
    common_window,
    load_cpf_targets,
    load_gnss_targets,
    load_leo_targets,
)
from leo_obs.visibility import VisibilityMask, visible_arcs  # noqa: E402

ARC_S, N_OBS, ARCS_PER_TARGET = 60.0, 20, 3
RANGE_M = {"leo": 4.0e6, "slr": 1.0e7, "gnss": None}   # stand-in for limiting magnitude

SENSORS = {
    "rate 0.1 s": C.SensorModel("rate", exposure_s=0.1),
    "sidereal 0.1 s": C.SensorModel("sidereal", exposure_s=0.1),
    "sidereal 0.5 s": C.SensorModel("sidereal", exposure_s=0.5),
}


def _all_files(path: str) -> list[str]:
    return sorted(p for p in glob.glob(os.path.join(path, "**", "*"), recursive=True) if os.path.isfile(p))


class Pool:
    """Visible arcs per target, with lazily built and cached frame designs."""

    def __init__(self, observer, targets, t0, t1, t_ref):
        self.observer, self.t_ref = observer, t_ref
        self.targets = {t.name: t for t in targets}
        self.arcs: dict[str, list[tuple[int, float]]] = {}
        gid = 0
        for t in targets:
            mask = VisibilityMask(max_range_m=RANGE_M[t.group])
            found = visible_arcs(observer, t.ephemeris, t0, t1, ARC_S, mask)
            self.arcs[t.name] = []
            for centre, _ in found:
                self.arcs[t.name].append((gid, centre))
                gid += 1
        self._cache: dict = {}

    def usable(self, group: str) -> list[str]:
        return [n for n, t in self.targets.items() if t.group == group and len(self.arcs[n]) >= ARCS_PER_TARGET]

    def arc(self, name: str, k: int, sensor_key: str):
        key = (name, k, sensor_key)
        if key not in self._cache:
            gid, centre = self.arcs[name][k]
            frames = C.build_arc(self.observer, self.targets[name].ephemeris, name, gid, centre,
                                 ARC_S, N_OBS, SENSORS[sensor_key], self.t_ref)
            self._cache[key] = (frames, [C.design(f) for f in frames])
        return self._cache[key]


def draw(pool: Pool, mix: tuple[tuple[str, int], ...], seed: int) -> list[tuple[str, int]]:
    """Pick targets and arcs for one campaign; independent of the sensor."""
    rng = np.random.default_rng(seed)
    picks = []
    for group, count in mix:
        names = pool.usable(group)
        if len(names) < count:
            raise SystemExit(f"only {len(names)} usable {group} targets, need {count}")
        for name in rng.choice(names, size=count, replace=False):
            for k in rng.choice(len(pool.arcs[name]), size=ARCS_PER_TARGET, replace=False):
                picks.append((str(name), int(k)))
    return picks


def score(pool: Pool, picks, sensor_key: str, config: C.CalibConfig, orbit_class: str | None = None):
    frames, designs = [], []
    for name, k in picks:
        f, d = pool.arc(name, k, sensor_key)
        frames += f
        designs += d
    priors = {}
    for name, _ in picks:
        tgt = pool.targets[name]
        if isinstance(orbit_class, dict):
            cls = orbit_class.get(tgt.group, tgt.orbit_class)
        else:
            cls = orbit_class or tgt.orbit_class
        priors[name] = ORBIT_PRIORS_M[cls]
    layout = C.build_layout(frames, config, priors)
    cov = C.covariance(C.information(frames, designs, layout))
    plate = float(np.mean([f.plate_solved for f in frames]))
    if cov is None:
        return np.inf, plate, np.nan
    s_lat = float(np.sqrt(cov[0, 0]))
    s_exp = np.nan
    if "exposure" in layout.names:
        i = layout.index("exposure")
        s_exp = float(np.sqrt(cov[i, i]))
    return s_lat, plate, s_exp


def run_rows(pool, rows, draws):
    """rows: (label, mix, sensor_key, config, orbit_class).  Returns summaries."""
    out = []
    for label, mix, sensor_key, config, orbit_class in rows:
        vals = [score(pool, draw(pool, mix, s), sensor_key, config, orbit_class) for s in range(draws)]
        lat = np.array([v[0] for v in vals])
        out.append({
            "label": label,
            "median": float(np.median(lat)),
            "p10": float(np.percentile(lat, 10)),
            "p90": float(np.percentile(lat, 90)),
            "plate": float(np.mean([v[1] for v in vals])),
            "exp": float(np.nanmedian([v[2] for v in vals])) if not all(np.isnan(v[2]) for v in vals) else np.nan,
        })
        print(f"  {label:55s} median {out[-1]['median'] * 1e6:10.1f} us", flush=True)
    return out


def us(x: float) -> str:
    if not np.isfinite(x):
        return "singular"
    return f"{x * 1e6:,.1f}" if x < 1e-2 else f"{x * 1e3:,.1f} ms"


def table(rows, extra: str | None = None) -> list[str]:
    head = "| configuration | plate-solved frames | σ_latency median (µs) | p10 | p90 |"
    sep = "|---|---|---|---|---|"
    if extra == "exp":
        head += " σ_exposure median (µs) |"
        sep += "---|"
    lines = [head, sep]
    for r in rows:
        line = f"| {r['label']} | {r['plate']:.0%} | {us(r['median'])} | {us(r['p10'])} | {us(r['p90'])} |"
        if extra == "exp":
            line += f" {us(r['exp']) if np.isfinite(r['exp']) else '—'} |"
        lines.append(line)
    return lines


def requirement(rows, values, limit_s: float) -> str:
    ok = [v for r, v in zip(rows, values) if r["median"] <= limit_s]
    return f"none of the tested values (smallest {min(values):g}″)" if not ok else f"≤ {max(ok):g}″"


def ut(x: float) -> str:
    """Time with its unit, for prose."""
    if not np.isfinite(x):
        return "singular"
    return f"{x * 1e6:,.0f} µs" if x < 1e-2 else f"{x * 1e3:,.1f} ms"


def ratio(a: dict, b: dict) -> str:
    return f"{a['median'] / b['median']:.0f}×" if np.isfinite(a["median"]) and b["median"] > 0 else "—"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--observer", required=True, help="directory with observer SP3/EOF files")
    ap.add_argument("--sat", required=True)
    ap.add_argument("--leo", required=True, help="Track B directory (cryosat2/, swarm-a/, swarm-b/)")
    ap.add_argument("--slr", required=True, help="directory of ILRS CPF files")
    ap.add_argument("--gnss", required=True, help="directory of IGS SP3 files")
    ap.add_argument("--draws", type=int, default=40)
    ap.add_argument("--cache", default=None, help="pickle cache directory for parsed orbits")
    ap.add_argument("--out", default="results/calibration/calibration_study.md")
    args = ap.parse_args()

    t_start = time.time()
    obs_files = sorted(glob.glob(os.path.join(args.observer, "*.EOF")) + glob.glob(os.path.join(args.observer, "*.sp3*")))
    observer = cached(f"observer-{args.sat}", obs_files,
                      lambda: Sp3Ephemeris(load_orbit_series(obs_files, args.sat)), args.cache)
    leo_files, slr_files, gnss_files = _all_files(args.leo), _all_files(args.slr), _all_files(args.gnss)
    leo = cached("leo", leo_files, lambda: load_leo_targets(args.leo), args.cache)
    slr = cached("slr", slr_files, lambda: load_cpf_targets(args.slr), args.cache)
    gnss = cached("gnss", gnss_files, lambda: load_gnss_targets(args.gnss), args.cache)
    targets = leo + slr + gnss
    t0, t1 = common_window([observer] + [t.ephemeris for t in targets])
    t_ref = 0.5 * (t0 + t1)
    print(f"loaded {len(leo)} LEO, {len(slr)} SLR, {len(gnss)} GNSS targets in {time.time() - t_start:.0f} s; "
          f"window {(t1 - t0) / 86400:.2f} d", flush=True)

    pool = Pool(observer, targets, t0, t1, t_ref)
    counts = {g: (len(pool.usable(g)), int(np.median([len(pool.arcs[n]) for n in pool.usable(g)] or [0])))
              for g in ("leo", "slr", "gnss")}
    print("usable targets / median arcs:", counts, flush=True)

    LEO3, SLR3, GNSS3 = (("leo", 3),), (("slr", 3),), (("gnss", 3),)
    base = C.CalibConfig(pointing="constant")
    stream = C.CalibConfig(pointing="constant", exposure=True)

    print("table 1: sensor mode", flush=True)
    t1_rows = run_rows(pool, [
        ("LEO ×3, rate track, 0.1 s", LEO3, "rate 0.1 s", base, None),
        ("LEO ×3, sidereal, 0.1 s streak", LEO3, "sidereal 0.1 s", stream, None),
        ("LEO ×3, sidereal, 0.5 s streak", LEO3, "sidereal 0.5 s", stream, None),
        ("GNSS ×3, rate track, 0.1 s", GNSS3, "rate 0.1 s", base, None),
        ("GNSS ×3, sidereal, 0.5 s streak", GNSS3, "sidereal 0.5 s", stream, None),
    ], args.draws)

    print("table 2: pointing stability", flush=True)
    stabilities = (0.1, 0.3, 1.0, 3.0, 10.0)
    t2_spec = [("constant over campaign", LEO3, "rate 0.1 s", C.CalibConfig(pointing="constant"), None),
               ("constant + once-per-orbit (10″ prior)", LEO3, "rate 0.1 s", C.CalibConfig(pointing="harmonic"), None)]
    t2_spec += [(f"per-pass, stability {s:g}″", LEO3, "rate 0.1 s",
                 C.CalibConfig(pointing="per-pass", pass_stability_arcsec=s), None) for s in stabilities]
    t2_spec += [("per-pass, unconstrained", LEO3, "rate 0.1 s", C.CalibConfig(pointing="per-pass"), None),
                ("reference: sidereal 0.5 s (plate-solved)", LEO3, "sidereal 0.5 s", stream, None)]
    t2_rows = run_rows(pool, t2_spec, args.draws)

    print("table 3: target orbit quality", flush=True)
    classes = ("slr-precise", "gnss-igs", "leo-pod", "slr-cpf", "tle")
    per_pass = C.CalibConfig(pointing="constant", exposure=True, target_orbits="per-pass")
    t3_spec = []
    for c in classes:
        t3_spec.append((f"{c} (along-track {ORBIT_PRIORS_M[c][1]:g} m), constant per target", LEO3,
                        "sidereal 0.5 s", stream, c))
        t3_spec.append((f"{c} (along-track {ORBIT_PRIORS_M[c][1]:g} m), independent per pass", LEO3,
                        "sidereal 0.5 s", per_pass, c))
    t3_spec += [("orbits treated as perfect (Phase 1 assumption)", LEO3, "sidereal 0.5 s",
                 C.CalibConfig(pointing="constant", exposure=True, target_orbits="fixed"), None)]
    t3_rows = run_rows(pool, t3_spec, args.draws)

    print("table 4: target mix", flush=True)
    real_pointing = C.CalibConfig(pointing="per-pass", pass_stability_arcsec=3.0)
    mixes = (("LEO ×3", LEO3), ("SLR ×3", SLR3), ("GNSS ×3", GNSS3),
             ("LEO ×2 + GNSS ×1", (("leo", 2), ("gnss", 1))),
             ("LEO + SLR + GNSS", (("leo", 1), ("slr", 1), ("gnss", 1))))
    t4_spec = []
    slr_precise = {"slr": "slr-precise"}   # CPF gives the geometry; calibration uses post-fit orbits
    for label, mix in mixes:
        t4_spec.append((f"{label}, rate track, 3″/pass", mix, "rate 0.1 s", real_pointing, slr_precise))
        t4_spec.append((f"{label}, sidereal 0.5 s", mix, "sidereal 0.5 s", stream, slr_precise))
    t4_rows = run_rows(pool, t4_spec, args.draws)

    s1 = C.SensorModel("rate")
    s2 = SENSORS["sidereal 0.5 s"]
    inputs = obs_files + leo_files + slr_files + gnss_files
    lines = header("tools/calibration_study.py", {
        "observer": f"{args.sat}", "window_days": f"{(t1 - t0) / 86400:.3f}", "draws": args.draws,
        "seeds": f"0..{args.draws - 1}", "arc": f"{ARC_S:g} s, {N_OBS} frames, {ARCS_PER_TARGET} arcs/target",
        "range_limits_m": RANGE_M, "visibility": VisibilityMask(),
        "sensor_rate": s1, "sensor_sidereal": s2,
    }, inputs)
    lines += [
        "# Clock-latency calibration: sensor, pointing and target-orbit models", "",
        f"Observer: {args.sat} precise orbit, {(t1 - t0) / 86400:.2f} d. Usable targets (≥ {ARCS_PER_TARGET} visible arcs): "
        f"LEO {counts['leo'][0]}, SLR {counts['slr'][0]}, GNSS {counts['gnss'][0]}; median visible arcs per target "
        f"{counts['leo'][1]} / {counts['slr'][1]} / {counts['gnss'][1]}.", "",
        "Each campaign: 3 targets × 3 arcs × 20 frames over 60 s. Arcs pass the observability mask: target sunlit, "
        "≥ 40° from the Sun, ≥ 5° above the Earth limb, rate ≤ 1°/s, range ≤ 4,000 km (LEO) / 10,000 km (SLR). "
        f"{args.draws} paired draws per row. Fitted in every row: latency, drift, pointing as stated, and per-target "
        "RTN orbit offsets with the class prior. σ_latency is a Cramér–Rao bound for this model.", "",
        "Noise: 0.2″ centroid per endpoint; 0.1″ plate solution per frame when stars are usable, otherwise 5″ "
        "per-frame attitude knowledge. In rate-track mode, stars are usable only if their trail (target rate × "
        "exposure) is ≤ 10″.", "",
        "## Findings", "",
        f"1. **Track sidereal and fit the streak endpoints.** For LEO targets, sidereal tracking gives "
        f"{ratio(t1_rows[0], t1_rows[2])} lower σ_latency than rate tracking "
        f"({ut(t1_rows[2]['median'])} vs {ut(t1_rows[0]['median'])} median). In rate tracking only "
        f"{t1_rows[0]['plate']:.0%} of LEO frames keep usable stars.",
        f"2. **Rate tracking sets a pointing-stability requirement.** For a median σ_latency ≤ 1 ms the "
        f"pass-to-pass pointing must be stable to {requirement(t2_rows[2:7], stabilities, 1e-3)}; for ≤ 100 µs, "
        f"{requirement(t2_rows[2:7], stabilities, 1e-4)}. With unconstrained per-pass pointing the median is "
        f"{ut(t2_rows[7]['median'])}.",
        f"3. **Target orbits must be precise and stable.** With orbit errors independent per pass, TLE-class "
        f"orbits give {ut(t3_rows[9]['median'])} against {ut(t3_rows[1]['median'])} for laser-ranging-grade "
        f"orbits ({ratio(t3_rows[9], t3_rows[1])}). Precise products cost almost nothing relative to perfect "
        f"orbits ({ut(t3_rows[1]['median'])} vs {ut(t3_rows[10]['median'])}).",
        f"4. **GNSS targets help only when they rescue the plate solve.** Seen from LEO they move several times "
        f"slower than LEO targets, so each frame carries less timing signal: GNSS ×3 in sidereal mode gives "
        f"{ut(t1_rows[4]['median'])} against {ut(t1_rows[2]['median'])} for LEO ×3. In rate tracking their "
        f"stars stay usable ({t1_rows[3]['plate']:.0%} of frames), so replacing one of three LEO targets with a "
        f"GNSS satellite lowers the rate-track median from {ut(t4_rows[0]['median'])} to "
        f"{ut(t4_rows[6]['median'])}.", "",
        "## 1. Sensor mode", "",
        *table(t1_rows, "exp"), "",
        "In rate tracking, stars trail at the target's apparent rate. A frame whose star trail exceeds 10″ has no "
        "plate solve and depends on the 5″ attitude solution and the misalignment model. Sidereal tracking keeps "
        "the stars as points, measures the target against them in every frame, and estimates the "
        "exposure-duration error from the two streak endpoints. Exposure length does not change σ_latency "
        "here because endpoint noise is held at 0.2″; in practice a longer streak spreads the target's light and "
        "degrades the endpoint centroid, which this model does not include.", "",
        "## 2. Pointing stability (rate track, LEO ×3, frames not plate-solved)", "",
        *table(t2_rows), "",
        "## 3. Target orbit quality (sidereal 0.5 s, LEO ×3, plate-solved)", "",
        *table(t3_rows), "",
        "How the orbit error is modelled matters as much as its size. Within one 60 s arc a free RTN offset can "
        "absorb any constant relative-position shift, including the observer's own timing signature, so an "
        "error that is independent per pass leaves only the curvature of each arc to carry the latency. A "
        "constant offset per target is separable across passes days apart because the RTN frame rotates "
        "relative to the observer. Errors in precise products are small and slowly varying (closer to the "
        "first case); TLE and prediction errors grow along-track and differ from pass to pass (the second "
        "case). Calibration targets therefore need precise orbits from laser ranging or GNSS POD.", "",
        "## 4. Target mix", "",
        *table(t4_rows), "",
        "SLR targets take the `slr-precise` prior here: the CPF predictions supply the geometry, and a real "
        "calibration would use the post-fit laser-ranging orbit. Rate-track rows assume 3″ pass-to-pass "
        "pointing stability.", "",
        "## Reading", "",
        "- These are formal bounds. They assume white noise, the stated priors and correct models. Use them to "
        "rank designs and set requirements, not as accuracy claims.",
        "- Not modelled: target brightness and detection probability, star density at the limiting magnitude, "
        "attitude error correlated across frames, lens distortion, and target orbit errors that vary within an arc.",
        "- Orbit priors are class assumptions (`leo_obs/targets.py`); replace them with the actual product accuracy.",
        "",
    ]
    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    with open(args.out, "w") as fh:
        fh.write("\n".join(lines))
    print(f"wrote {args.out} in {time.time() - t_start:.0f} s")


if __name__ == "__main__":
    main()
