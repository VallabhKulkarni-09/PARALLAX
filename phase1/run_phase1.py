#!/usr/bin/env python3
"""Phase 1 driver: observability sweep, geometry controls, noise, recovery.

Run from the ``phase1`` directory:

    ../.venv/bin/python run_phase1.py

Writes ``results/phase1_sweep.csv``, ``results/phase1_report.md`` and
``results/phase1_figures.png``.
"""

from __future__ import annotations

import csv
from pathlib import Path

import numpy as np

from leo_obs.constants import ARCSEC, DEFAULT_OWN_POSITION_SIGMA_M
from leo_obs.provenance import header
from leo_obs.sweep import (
    default_scenarios,
    inclination_study,
    injection_recovery,
    noise_study,
    own_position_direction_study,
    own_position_sensitivity,
    own_position_study,
    pass_sampling_study,
    raan_study,
    run_sweep,
)


def _fmt(v: float, digits: int = 3) -> str:
    if not np.isfinite(v):
        return "inf"
    return f"{v:.{digits}g}"


def _figures(incl_rows, raan_rows, noise_rows, pass_rows, out: Path) -> None:
    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except Exception:
        return

    fig, axes = plt.subplots(1, 4, figsize=(19, 4.2))
    ax1, ax2, ax3, ax4 = axes

    def bars(ax, rows, title):
        labels = [r[0] for r in rows]
        corr = [r[4] for r in rows]
        ax.bar(range(len(labels)), corr, color="#3b6ea5")
        ax.set_xticks(range(len(labels)))
        ax.set_xticklabels(labels, rotation=25, ha="right", fontsize=8)
        ax.set_ylim(0, 1.05)
        ax.axhline(0.99, color="crimson", ls="--", lw=1)
        ax.set_title(title, fontsize=10)

    bars(ax1, incl_rows, "Inclination diversity (first N passes)")
    ax1.set_ylabel("max |corr(timing, pointing)|")

    bars(ax2, raan_rows, "RAAN diversity at fixed inclination")
    ax2.set_ylabel("max |corr(timing, pointing)|")

    labels = [r[0] for r in pass_rows]
    first = [r[1] for r in pass_rows]
    spread = [r[2] for r in pass_rows]
    x = np.arange(len(labels))
    ax3.bar(x - 0.2, first, 0.4, label="first N", color="#3b6ea5")
    ax3.bar(x + 0.2, spread, 0.4, label="spread", color="#c0703b")
    ax3.set_xticks(x)
    ax3.set_xticklabels(labels, rotation=25, ha="right", fontsize=8)
    ax3.set_ylim(0, 1.05)
    ax3.axhline(0.99, color="crimson", ls="--", lw=1)
    ax3.set_title("Pass sampling: clustered vs spread", fontsize=10)
    ax3.legend(fontsize=8)

    sig = [r[0] for r in noise_rows]
    dt = [r[1] for r in noise_rows]
    ax4.loglog(sig, dt, "o-", color="#3b6ea5")
    ax4.set_xlabel("centroid sigma (arcsec)")
    ax4.set_ylabel("CRLB on timing bias (ms)")
    ax4.set_title("Formal timing precision vs. centroid noise", fontsize=10)

    fig.tight_layout()
    fig.savefig(out / "phase1_figures.png", dpi=160)
    plt.close(fig)


def main() -> None:
    out = Path(__file__).parent / "results"
    out.mkdir(exist_ok=True)

    rows = run_sweep()
    incl_rows = inclination_study()
    raan_rows = raan_study()
    pass_rows = pass_sampling_study()

    mixed_name = "3 targets, 3 passes, mixed incl."
    mixed = next(
        (s for s in default_scenarios() if s.name == mixed_name), None
    )
    if mixed is None:
        raise RuntimeError(
            f"scenario {mixed_name!r} not found in default_scenarios()"
        )
    noise_rows = noise_study(mixed)
    ownpos_rows = own_position_study(mixed)
    ownpos_dir_rows = own_position_direction_study(
        mixed, magnitude_m=DEFAULT_OWN_POSITION_SIGMA_M
    )
    ownpos_sens = own_position_sensitivity(mixed)

    header = [
        "scenario",
        "n_obs",
        "n_targets",
        "n_passes",
        "mean_vrel_kms",
        "rank",
        "kappa_raw",
        "kappa_scaled",
        "max_corr_dt_pointing",
        "crlb_dt_ms",
        "crlb_pointing_arcsec",
    ]

    with (out / "phase1_sweep.csv").open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(header)
        for r in rows:
            w.writerow(
                [
                    r.scenario,
                    r.n_obs,
                    r.n_targets,
                    r.n_passes,
                    f"{r.mean_vrel_kms:.3f}",
                    r.rank,
                    _fmt(r.kappa_raw),
                    _fmt(r.kappa_scaled),
                    _fmt(r.max_corr, 4),
                    _fmt(r.crlb_dt_ms, 4),
                    _fmt(r.crlb_pointing_arcsec, 4),
                ]
            )

    lines: list[str] = []
    lines.append("# Phase 1 observability sweep\n")
    lines.append(
        "Synthetic circular orbits; observer at Sentinel-3A altitude/inclination "
        "(814 km, 98.65 deg); centroid sigma = 0.20 arcsec per axis.\n"
    )
    lines.append(
        "`kappa_raw` mixes seconds and radians and is **not** unit-invariant. "
        "`kappa_scaled` uses the scale vector (1 ms, 0.2 arcsec, 0.2 arcsec). "
        "`max_corr` is the scale-invariant headline: values near 1 mean the "
        "timing bias and a pointing component are degenerate.\n"
    )
    lines.append(
        "**Scope:** these are synthetic-observer results, and the multi-pass "
        "rows depend strongly on pass selection. The apparent inclination "
        "advantage below is a first-N pass-clustering artifact: it disappears "
        "under spread sampling (see the pass-sampling control) and is absent "
        "for the real-observer proxy and the real Sentinel-3A gate "
        "(`real_observer_cryosat2.md`, `real_observer_s3a.md`). Treat the "
        "inclination column as history, not a design rule.\n"
    )
    lines.append(
        "| scenario | obs | targets | passes | v_rel (km/s) | rank | kappa_raw | "
        "kappa_scaled | max corr | CRLB dt (ms) | CRLB point (arcsec) |"
    )
    lines.append("|---|---|---|---|---|---|---|---|---|---|---|")
    for r in rows:
        lines.append(
            f"| {r.scenario} | {r.n_obs} | {r.n_targets} | {r.n_passes} | "
            f"{r.mean_vrel_kms:.2f} | {r.rank} | {_fmt(r.kappa_raw)} | "
            f"{_fmt(r.kappa_scaled)} | {_fmt(r.max_corr, 4)} | "
            f"{_fmt(r.crlb_dt_ms, 4)} | {_fmt(r.crlb_pointing_arcsec, 4)} |"
        )

    lines.append("\n## Inclination-only control (3 targets, same altitude, first N passes)\n")
    lines.append(
        "Historical control. The spread-pass comparison is in the "
        "pass-sampling section below; the first-N gap here is the artifact.\n"
    )
    lines.append("| inclinations (deg) | v_rel (km/s) | rank | kappa_scaled | max corr |")
    lines.append("|---|---|---|---|---|")
    for label, vrel, rank, kappa, corr in incl_rows:
        lines.append(f"| {label} | {vrel:.2f} | {rank} | {_fmt(kappa)} | {_fmt(corr, 4)} |")

    lines.append("\n## Pass-sampling control\n")
    lines.append(
        "The sweep above uses the **first N passes** of a repeating orbit. Those "
        "passes occur at nearly the same relative phase, so the timing signature "
        "is nearly fixed across them. Selecting passes **spread across the "
        "window** instead samples many relative phases. Same scenarios, same "
        "observer, only the pass selection changes.\n"
    )
    lines.append("| scenario | max corr, first N | max corr, spread | obs (spread) |")
    lines.append("|---|---|---|---|")
    for label, first, spread, n_obs in pass_rows:
        lines.append(f"| {label} | {first:.4f} | {spread:.4f} | {n_obs} |")
    lines.append(
        "\nThis is the key control. Spreading the passes removes the apparent "
        "inclination advantage: the all-polar set falls from ~1.0 to ~0.24 and "
        "becomes *better* than the mixed set. The earlier inclination result was "
        "therefore confounded with first-N pass clustering, not a robust "
        "geometric property.\n"
    )

    lines.append("\n## RAAN-only control (3 targets, fixed inclination)\n")
    lines.append(
        "Tests whether inclination specifically matters, or whether node "
        "diversity alone is enough at fixed inclination. For a polar orbit a "
        "node change rotates the plane by roughly the node change; for a 50 deg "
        "orbit only by dOmega*sin(i).\n"
    )
    lines.append("| case | v_rel (km/s) | rank | kappa_scaled | max corr |")
    lines.append("|---|---|---|---|---|")
    for label, vrel, rank, kappa, corr in raan_rows:
        lines.append(f"| {label} | {vrel:.2f} | {rank} | {_fmt(kappa)} | {_fmt(corr, 4)} |")

    lines.append("\n## Own-position error injection (mixed scenario)\n")
    lines.append(
        "A constant observer offset along (1,1,1) is injected into the *truth* "
        "only; the estimator uses the nominal observer. Reported bias is what "
        "the estimator would attribute to timing/pointing if own-position error "
        "were unmodelled. This is a deterministic sensitivity test: no centroid "
        "noise is added, so the linear scaling with offset is exact, not "
        "noise-averaged.\n"
    )
    lines.append("| offset (m) | dt bias (ms) | pointing bias (arcsec) | residual RMS (arcsec) |")
    lines.append("|---|---|---|---|")
    for off, dt_bias, pt_bias, rms in ownpos_rows:
        lines.append(f"| {off:.0f} | {dt_bias:.4f} | {pt_bias:.4f} | {rms:.4f} |")

    lines.append("\n### Offset-direction sensitivity (5 m)\n")
    lines.append(
        "The (1,1,1) direction above is one ray through a 3-D sensitivity, not "
        "the worst case. Sweeping the direction at fixed magnitude:\n"
    )
    lines.append("| direction | dt bias (ms) | pointing bias (arcsec) | residual RMS (arcsec) |")
    lines.append("|---|---|---|---|")
    for label, dt_bias, pt_bias, rms in ownpos_dir_rows:
        lines.append(f"| {label} | {dt_bias:.4f} | {pt_bias:.4f} | {rms:.4f} |")

    lines.append(
        f"\nWorst case over all unit directions at "
        f"{DEFAULT_OWN_POSITION_SIGMA_M:g} m: timing "
        f"{DEFAULT_OWN_POSITION_SIGMA_M * ownpos_sens.max_timing_ms_per_m:.4f} ms; "
        f"pointing "
        f"{DEFAULT_OWN_POSITION_SIGMA_M * ownpos_sens.pointing_singular_arcsec_per_m[0]:.4f} arcsec. "
        "The split is strongly direction-dependent, and the residual is not "
        "monotonic with the pointing bias: a +z offset is absorbed almost "
        "entirely as pointing (largest pointing bias, smallest residual).\n"
    )
    lines.append(
        "Excess residual therefore flags *something* unmodelled, not "
        "own-position error specifically; a mis-specified distortion term or "
        "noise model would do the same. It is a detectability result, not a "
        "diagnosis.\n"
    )

    lines.append("\n## Noise study (3 targets, 3 passes, mixed incl.)\n")
    lines.append("| sigma (arcsec) | CRLB dt (ms) | CRLB pointing (arcsec) |")
    lines.append("|---|---|---|")
    for s, dt_ms, pt in noise_rows:
        lines.append(f"| {s:.1f} | {_fmt(dt_ms, 4)} | {_fmt(pt, 4)} |")

    injected = np.array([8.0e-3, 0.7 * ARCSEC, -0.4 * ARCSEC])
    inj, rec, crlb = injection_recovery(mixed, injected)
    lines.append("\n## Injection recovery (3 targets, 3 passes, mixed incl.)\n")
    lines.append("| parameter | injected | recovered | error | CRLB 1-sigma |")
    lines.append("|---|---|---|---|---|")
    names = ["dt (ms)", "east point (arcsec)", "north point (arcsec)"]
    conv = [1e3, 1.0 / ARCSEC, 1.0 / ARCSEC]
    for k in range(3):
        lines.append(
            f"| {names[k]} | {inj[k]*conv[k]:.4f} | {rec[k]*conv[k]:.4f} | "
            f"{(rec[k]-inj[k])*conv[k]:.4f} | {crlb[k]*conv[k]:.4f} |"
        )

    (out / "phase1_report.md").write_text("\n".join(lines) + "\n")
    _figures(incl_rows, raan_rows, noise_rows, pass_rows, out)

    print("\n".join(lines))
    print(f"\nWrote {out / 'phase1_sweep.csv'}")
    print(f"Wrote {out / 'phase1_report.md'}")
    print(f"Wrote {out / 'phase1_figures.png'}")


if __name__ == "__main__":
    main()
