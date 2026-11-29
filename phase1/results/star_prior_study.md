<!-- run record
tool: tools/synthetic_studies.py stars
commit: 3e85f4d2a489+dirty
generated_utc: 2026-11-29T11:09:59+00:00
observer: synthetic 814 km / 98.65°
sigma_arcsec: 0.2
priors_arcsec: (0.005, 0.01, 0.02, 0.05, 0.1, 0.2, 0.5, 1.0, 2.0, 5.0, 10.0, 20.0, 60.0)
-->

# Star-solution prior on pointing

A plate solve against stars constrains the pointing angles directly. It enters as a Gaussian prior of σ_prior per axis on the two pointing parameters. `none` is the published no-star case.

| σ_prior (″) | 1 pass, 300 s arc: max_corr | 1 pass, 300 s arc: σ_dt (ms) | 3 targets × 3 passes, spread: max_corr | 3 targets × 3 passes, spread: σ_dt (ms) |
|---|---|---|---|---|
| none | 0.9324 | 0.0996 | 0.4843 | 0.0149 |
| 0.005 | 0.1432 | 0.0357 | 0.1539 | 0.0132 |
| 0.01 | 0.2768 | 0.0369 | 0.2697 | 0.0135 |
| 0.02 | 0.4923 | 0.0408 | 0.3882 | 0.0142 |
| 0.05 | 0.7842 | 0.0577 | 0.4641 | 0.0147 |
| 0.1 | 0.8876 | 0.0780 | 0.4790 | 0.0149 |
| 0.2 | 0.9206 | 0.0921 | 0.4830 | 0.0149 |
| 0.5 | 0.9305 | 0.0982 | 0.4841 | 0.0149 |
| 1 | 0.9320 | 0.0992 | 0.4842 | 0.0149 |
| 2 | 0.9323 | 0.0995 | 0.4843 | 0.0149 |
| 5 | 0.9324 | 0.0995 | 0.4843 | 0.0149 |
| 10 | 0.9324 | 0.0996 | 0.4843 | 0.0149 |
| 20 | 0.9324 | 0.0996 | 0.4843 | 0.0149 |
| 60 | 0.9324 | 0.0996 | 0.4843 | 0.0149 |

![star prior](star_prior_study.png)

## Reading

A star prior only helps once it is tighter than the pointing uncertainty the target data already give, which is about σ_dt × |mean g|: roughly 0.08″ for the single 300 s arc. A typical plate solve (0.1″ or worse) therefore leaves both the correlation and σ_dt almost unchanged in this formal model, and multi-pass geometry is still what separates the terms. Stars matter much more in a real system, where unmodelled errors inflate the pointing uncertainty well above this formal floor. The remaining 'pointing' term is whatever the star solution does not remove: camera-to-attitude-sensor misalignment when the target frame has too few stars, streaked star images, or attitude taken from a sensor other than the camera.
