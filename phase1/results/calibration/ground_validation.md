<!-- run record
tool: tools/ground_validation.py fit
commit: d3f98aba75eb
generated_utc: 2026-12-18T04:02:21+00:00
site: graz (47.0671, 15.4934, 493.0 m)
observations: ground_sim_obs.csv
frames: 270
passes: 9
targets: lageos1, lares, starlette
orbit_prior_class: slr-precise
config: CalibConfig(drift=True, exposure=True, pointing='none', pointing_prior_arcsec=60.0, harmonic_prior_arcsec=10.0, pass_stability_arcsec=None, target_orbits='per-target', orbit_prior_scale=1.0)
file_meta: simulated, seed 7, orbit truth class slr-precise
input: ground_sim_obs.csv sha256=5869bc702a7332b8dc2042a6bec8bcc62b3269838477f26eb7645d28d2d658cf
input: lageos1_cpf_261028_30101.dgf sha256=bf2b263c165dba9ca31a93ef0ae9c2a796f538b46351da6a96399c6b07f2c582
input: starlette_cpf_261028_30101.dgf sha256=39ce20d9556f7237ef105c1ad644caeb22e996238bbabc2e6cdef9b118be7784
input: lares_cpf_261028_30101.dgf sha256=27b66d2880d7df97bd60119e86803e4f7d529faf0e773f8e9e7ffc7c6aea2fdb
-->

# Ground-telescope latency calibration

270 frames in 9 passes of lageos1, lares, starlette, observed from graz. Tracking: sidereal; time tag marks shutter start.

Fit: 2 iterations, χ²/dof = 0.918 (dof 1068), residual RMS 0.486″.

| parameter | estimate | 1σ | truth | (est − truth)/σ |
|---|---|---|---|---|
| latency | 12.5362 ms | 0.0537 ms | 12.5000 ms | +0.67 |
| drift | 2.1429 ns/s | 0.4318 ns/s | 3.0000 ns/s | -1.99 |
| exposure | 0.8161 ms | 0.0734 ms | 0.8000 ms | +0.22 |
| dR:lageos1 | 0.0000 m | 0.0100 m | 0.0000 m | +0.00 |
| dT:lageos1 | 0.0008 m | 0.0200 m | 0.0060 m | -0.26 |
| dN:lageos1 | -0.0005 m | 0.0200 m | -0.0055 m | +0.25 |
| dR:lares | -0.0003 m | 0.0100 m | 0.0006 m | -0.09 |
| dT:lares | 0.0009 m | 0.0200 m | 0.0268 m | -1.30 |
| dN:lares | 0.0007 m | 0.0200 m | -0.0098 m | +0.53 |
| dR:starlette | 0.0001 m | 0.0100 m | -0.0089 m | +0.90 |
| dT:starlette | -0.0015 m | 0.0200 m | -0.0091 m | +0.38 |
| dN:starlette | 0.0003 m | 0.0200 m | -0.0198 m | +1.01 |

Largest |estimate − truth| is 1.99σ across 12 parameters: **consistent** with the stated uncertainties.

## Aberration check

Plate-solved RA/Dec carry no stellar aberration. Fitting them as if they were model-apparent directions (skipping `astrometric_to_apparent`) gives:

- residual RMS 11.84″ (vs 0.486″), χ²/dof 525.0
- latency 10.760 ms (vs 12.536 ms)

The ~20″ annual-aberration offset cannot be absorbed by a time shift, so it shows up as a misfit and a biased latency. A real reduction must apply the conversion.

## What this does and does not show

- With a simulated file it checks the pipeline end to end: file format, UTC tags, aberration conversion, plate-solved noise model, joint fit with target-orbit offsets, and the covariance.
- With a real file the latency estimate is only as good as the reference orbit (the orbit prior class above). Use a post-fit laser-ranging orbit, not a CPF prediction, and compare against a lab latency measurement of the camera.
