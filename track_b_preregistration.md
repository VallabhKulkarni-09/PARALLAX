# Track B pre-registration — real-target validation

Written before any real-target ephemeris is acquired or any `max_corr` value is
computed for real targets. The point of this file is that the decision rule
cannot be adjusted after seeing the result.

## Question

The 3-pass median `max_corr` for a real Sentinel-3A observer with **synthetic
circular targets** is ≈0.18 (p10 0.08, p90 0.42). Does that survive when the
targets are **real satellites with real ephemerides**?

## Design (fixed)

- **Observer:** Sentinel-3A, the same six EOF files and 6.08-day window used in
  `real_observer_s3a.md`.
- **Targets:** 2–4 real LEO satellites with precise orbits covering the whole
  window. Candidate pool, fixed now: Sentinel-3B, Sentinel-6A, CryoSat-2,
  Jason-3, Swarm-A, Swarm-B.
- **Target selection rule:** take the candidates with complete ephemeris
  coverage over the full window, in the order listed above, until 4 are chosen.
  Target identity is decided *before* any `max_corr` is computed. Targets are
  never chosen or dropped on the basis of their resulting correlation.
- **Sampling:** identical pass-finding parameters to the synthetic real-observer
  run (`dt = 30 s`, `r_max = 4000 km`), identical noise model (0.20″ per axis),
  40 random pass draws, 3 passes per target.
- **Metric:** median `max_corr` across draws, with p10/p90 and a per-target
  breakdown.

## Decision rule (fixed)

Let `M_syn = 0.18`, `M_real` = real-target 3-pass median, and the synthetic
p10–p90 band be `[0.08, 0.42]`.

| outcome | condition | consequence |
|---|---|---|
| **Survives** | `M_real` inside `[0.08, 0.42]` **and** `|M_real − M_syn| ≤ 0.05` | Headline is not an artefact of idealised targets. Keep the number. |
| **Shifts materially** | `|M_real − M_syn| > 0.05` **and** `M_real < 0.5` | Replace the number, keep the qualitative claim (separable at 3 passes). Report the shift plainly. |
| **Artefact** | `M_real ≥ 0.5` **or** `M_real` outside `[0.08, 0.42]` by more than 0.05 | The synthetic headline was an artefact of idealised orbits. Correct `external_note.md` and the README, and state that the pre-registered rule triggered the correction. |

**Why 0.05.** At 3 passes the draw-to-draw interquartile width is roughly 0.05
and the p10–p90 half-width is roughly 0.17. A shift smaller than one quartile is
not distinguishable from pass-selection noise at 40 draws. The threshold is set
to the noise floor, not to whatever makes the result look good.

## Failure conditions

- A target with ephemeris gaps over the window is dropped **before** any
  correlation is computed, and replaced by the next candidate in the fixed list.
- If fewer than two real targets have full coverage, Track B cannot run; report
  that and stop rather than substitute synthetic targets silently.

## What will not be done

- No changing the draw count, noise model, or pass parameters after seeing
  `M_real`.
- No target selection by resulting correlation.
- No re-running with different seeds to obtain a friendlier median. The tool's
  fixed seed policy is used as-is.
- No post-hoc redefinition of "survives".

## Reporting

- `M_real` with p10/p90 and per-target medians.
- An explicit statement of which row of the decision table was hit.
- If **Artefact**, the external note is corrected and the correction is
  attributed to this pre-registered rule, not presented as a new finding.
