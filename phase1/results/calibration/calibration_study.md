<!-- run record
tool: tools/calibration_study.py
commit: d3f98aba75eb
generated_utc: 2026-12-18T04:05:43+00:00
observer: S3A
window_days: 6.081
draws: 40
seeds: 0..39
arc: 60 s, 20 frames, 3 arcs/target
range_limits_m: {'leo': 4000000.0, 'slr': 10000000.0, 'gnss': None}
visibility: VisibilityMask(sun_exclusion_deg=40.0, require_sunlit=True, limb_clearance_deg=5.0, atmosphere_m=100000.0, max_range_m=None, max_rate_deg_s=1.0, min_elevation_deg=None, max_sun_elevation_deg=-12.0)
sensor_rate: SensorModel(tracking='rate', exposure_s=0.1, tag_convention='start', sigma_centroid_arcsec=0.2, sigma_plate_arcsec=0.1, sigma_attitude_arcsec=5.0, max_star_trail_arcsec=10.0)
sensor_sidereal: SensorModel(tracking='sidereal', exposure_s=0.5, tag_convention='start', sigma_centroid_arcsec=0.2, sigma_plate_arcsec=0.1, sigma_attitude_arcsec=5.0, max_star_trail_arcsec=10.0)
input: S3A_OPER_AUX_POEORB_POD__20261123T074830_V20261028T215942_20261029T235942_DGNS.EOF sha256=361f45ae67afaa6f3ed2617fe1597775edbe914e4e056a2749489e77fe30d795
input: S3A_OPER_AUX_POEORB_POD__20261124T074955_V20261029T215942_20261030T235942_DGNS.EOF sha256=d8613bfce1efe6beb9df5eb866c976ac67caac136b5073b7bf25379f2a19129f
input: S3A_OPER_AUX_POEORB_POD__20261125T075010_V20261030T215942_20261031T235942_DGNS.EOF sha256=239b572861535be82d8519e3829fffe452d96ba114ddf2b8c82728bedc8a514d
input: S3A_OPER_AUX_POEORB_POD__20261126T074926_V20261031T215942_20261101T235942_DGNS.EOF sha256=93e4a6888a4b35833f44250d0e6e73ed4c2dc7701405adf0490f833f0f948b3e
input: S3A_OPER_AUX_POEORB_POD__20261127T074925_V20261101T215942_20261102T235942_DGNS.EOF sha256=21efef52201bc085d885c2644c84222be3e87c47c686845fa837f329ae6ecbaa
input: S3A_OPER_AUX_POEORB_POD__20261128T074932_V20261102T215942_20261103T235942_DGNS.EOF sha256=28684c48ef11c01e74c778b34d54f48dac0badd23a9848bae6dbceef0b500827
input: 261028.cs2.v4.sp3.gz sha256=c2fd2939cf0acf6978d11715ac87d90ce17d2a551d4e0dd8b685fd8129be2c83
input: 261029.cs2.v4.sp3.gz sha256=f2e08ad41ca92187cec38f84a7f9f303d03bab8090c9830deb2a1941d3c8d448
input: 261030.cs2.v4.sp3.gz sha256=ec693a2e7a1de7d0ad1b1eabd6ed3a431d8d4ebf1568e760f1f23bdf9d91b5a8
input: 261031.cs2.v4.sp3.gz sha256=2bddbaf89385b5d3743698e7a3c97d9a258d4b8e18e51c5775ccf6e0cee3bf2f
input: 261101.cs2.v4.sp3.gz sha256=9493673da2022bb6492aac5b7ae2cc36531a5ad46cd8be9feb4b124315ac9e41
input: 261102.cs2.v4.sp3.gz sha256=f60a01fd1544c12df4767dd37b4e166ce989cb1b0abb63d8d9c164cdb8aeded3
input: 261103.cs2.v4.sp3.gz sha256=e1d0d98e98ac092e3928b9b92720653b0c3a3357c2b46296ba4b8c0f7320f63a
input: 261104.cs2.v4.sp3.gz sha256=04e674f46302e073cf5f6deece0e05f70d8b6113235e140bef33035b478d4199
input: S3B_OPER_AUX_POEORB_POD__20261122T080439_V20261027T215942_20261028T235942_DGNS.EOF sha256=1ad0ec23ed76d06341a410f8958b7473ad845497613cc5de25ada7e8ff4843d3
input: S3B_OPER_AUX_POEORB_POD__20261123T080340_V20261028T215942_20261029T235942_DGNS.EOF sha256=8b402d9cbb439f4c1d32944c1dfc1ad152482e1a72806430a0ec65dda2bdca1a
input: S3B_OPER_AUX_POEORB_POD__20261124T080445_V20261029T215942_20261030T235942_DGNS.EOF sha256=34a973bee94cbff3f9e3483ebbc1335423d71e2c92dc0b9326f735f36a163f7b
input: S3B_OPER_AUX_POEORB_POD__20261125T080447_V20261030T215942_20261031T235942_DGNS.EOF sha256=cce94d184372dfaa5279175385cc62392289c7876d881ccf26361b768d72536f
input: S3B_OPER_AUX_POEORB_POD__20261126T080444_V20261031T215942_20261101T235942_DGNS.EOF sha256=52850e7b1034e07be77083de012f31ed4e81791cde4a32e0fe63fbaae3837bac
input: S3B_OPER_AUX_POEORB_POD__20261127T080439_V20261101T215942_20261102T235942_DGNS.EOF sha256=a9744e02e85640d51a95fc4739e08a7b3f2095e050b63b47920ff90679c36348
input: S3B_OPER_AUX_POEORB_POD__20261128T080433_V20261102T215942_20261103T235942_DGNS.EOF sha256=fc9e5f082c5c2c3a012932b3076a0264adf1bc356667a9ed2df9a4abda772405
input: S3B_OPER_AUX_POEORB_POD__20261129T080439_V20261103T215942_20261104T235942_DGNS.EOF sha256=c3e9dbdde719aeb29cf73d644b18ea5984e51c226c41550ea89e5a2b1abc5b68
input: SWRAesoc24422.sp3.gz sha256=3f48c20fcf2958a60f665591d39f75b56724945a39381e6baccb8570a7aa3802
input: SWRAesoc24423.sp3.gz sha256=1319a9349714ea419426cd9a6c4bce254b21470e5241873e739fd39a525c1d4a
input: SWRAesoc24424.sp3.gz sha256=f7f8db7879050c44f9d0c2c457b84a4fd3ced13cc29abb122cc82662e14f0b3b
input: SWRAesoc24425.sp3.gz sha256=ac8506fa2088d0380cc41573cc02ebca41ad98188b71dde6ee4f276ce4e30965
input: SWRAesoc24426.sp3.gz sha256=bc0c86a97d991ee76e18903aef7ae5a81bbe8e686013062c7332042379a7acdf
input: SWRAesoc24430.sp3.gz sha256=fefeae7658bde1ea5c979cc8b9aafae6898022dd0a977b8f3a1ba71951bc6ab5
input: SWRAesoc24431.sp3.gz sha256=0506251810acddda3d03ee04d7cf63c196b362a2c834c378de96543c1a0ece65
input: SWRAesoc24432.sp3.gz sha256=a541512386849f050b9dca150779982f0dc30a72bca64e1f141961b0c5fd40c8
input: SWRAesoc24433.sp3.gz sha256=870a9cef1852f35050a4bf41c2160d5ca0bb00a622c00aaea62bbc5a523b9eae
input: SWRAesoc24434.sp3.gz sha256=1327af610ef1f066c13f031e427ea9123b0a7bf75bbdefbc0b4f263df9411e27
input: SWRBesoc24422.sp3.gz sha256=eb37dc006a8246ca90abe57624e35fce771c563a20b7fb9e1283ba88012bedfb
input: SWRBesoc24423.sp3.gz sha256=47358cf04502347bd9cb6422d01062ecb6ccaccfee5000ca308d104b44903927
input: SWRBesoc24424.sp3.gz sha256=8c495bed85807d88b87dd5f02166a83244d1ce0bdbd5359492207bcff7315379
input: SWRBesoc24425.sp3.gz sha256=dde19fee14c423d4d34a5f3236e2ec0f7e8b8ec355f4fb6d00a9e9d934f4ca47
input: SWRBesoc24426.sp3.gz sha256=c14afe3e45e8efb282ea673138197355788c70357c3dd16a2fc1c8e3012dcd58
input: SWRBesoc24430.sp3.gz sha256=73a230c8d7ee67900d6138a1115f3dae4ec879e6ea492ff4abf579d77b65f844
input: SWRBesoc24431.sp3.gz sha256=ed5635bd1644584dc75138dc9d654747d6849e3c508157ec1c8fffcb00c633e4
input: SWRBesoc24432.sp3.gz sha256=d670ba10dba659ea317e0e80ad74f4698c2ce3169554f78dc9b4c18079974271
input: SWRBesoc24433.sp3.gz sha256=e3f2936af6bbd1b0d496d55b7dee8bbe26077f7681aea82f7b120672d3ae2c67
input: SWRBesoc24434.sp3.gz sha256=9fc0a700010c84cd29855b561dd870a829d01e2cc973adad4c9f12440c789a09
input: ajisai_cpf_261028_30101.dgf sha256=22a851981bbf8ad5681a2ece1788c769d616c7e7ae3452006b61289041dc24d3
input: etalon1_cpf_261028_30101.dgf sha256=95d225b559a01cbc56deb3bbb8126776c536d2b5e8d44d26a87b4f853ad7fbf3
input: etalon2_cpf_261028_30101.dgf sha256=086a880efeed569083d3f744f3038bc0d43c95cc73b5734dc99391cc82a92812
input: lageos1_cpf_261028_30101.dgf sha256=bf2b263c165dba9ca31a93ef0ae9c2a796f538b46351da6a96399c6b07f2c582
input: lageos2_cpf_261028_30101.dgf sha256=de6ec7b2aa1e1e0ab5c48a73e81f9fac38cb75c8022542c3ed42d1247bcbe776
input: lares2_cpf_261028_30101.dgf sha256=9c61d814f5f6a3fe6a8560efe74855b12109376fdbe8035e0163cd5f82d43335
input: lares_cpf_261028_30101.dgf sha256=27b66d2880d7df97bd60119e86803e4f7d529faf0e773f8e9e7ffc7c6aea2fdb
input: larets_cpf_261028_30101.dgf sha256=1b8162a7d9ef7311553f01e5c50c11f45e1d6ff4d4bfdade60b6169d57a56d6a
input: starlette_cpf_261028_30101.dgf sha256=39ce20d9556f7237ef105c1ad644caeb22e996238bbabc2e6cdef9b118be7784
input: stella_cpf_261028_30101.dgf sha256=fa9ca4a1601d8b699462833aa7dff9b5bcd205f4520372b4cf3e424a0c0cb066
input: IGS0OPSRAP_20263010000_01D_15M_ORB.SP3.gz sha256=5ef8a9a95d7ed5a235698d52721f54cc171b5f684eafcc1e5cd7c643a8e1e425
input: IGS0OPSRAP_20263020000_01D_15M_ORB.SP3.gz sha256=d94c764f17e3dd86a59d04b387b9d02a2189b672b7bc621f3e72c7fd51673966
input: IGS0OPSRAP_20263030000_01D_15M_ORB.SP3.gz sha256=c62a816d3c21741a9a737d78310eadabc1c59f8975d27cd0b7c723e72f4284b1
input: IGS0OPSRAP_20263040000_01D_15M_ORB.SP3.gz sha256=4a4c3be9c76f8bbc95a11651a9fb9799e1d7aa902085740a718428d505ce78bd
input: IGS0OPSRAP_20263050000_01D_15M_ORB.SP3.gz sha256=dc4d47189b6bf566e09613736e6ca94c54c017119d431275646df48ce33d6f60
input: IGS0OPSRAP_20263060000_01D_15M_ORB.SP3.gz sha256=3981477c9c9c102ba4c03bc6666cf42d3d797019f687d29d1c804c4ed38b490b
input: IGS0OPSRAP_20263070000_01D_15M_ORB.SP3.gz sha256=99a9dd75532fabb07b631467d58fcd45f6f6acd498ecae4247d5a507a1db3263
input: IGS0OPSRAP_20263080000_01D_15M_ORB.SP3.gz sha256=89e85d3924faf4ba7622a9886f927d68f67a11a82cd46e820e1cfc2b5d960bfc
-->

# Clock-latency calibration: sensor, pointing and target-orbit models

Observer: S3A precise orbit, 6.08 d. Usable targets (≥ 3 visible arcs): LEO 3, SLR 7, GNSS 32; median visible arcs per target 33 / 77 / 93.

Each campaign: 3 targets × 3 arcs × 20 frames over 60 s. Arcs pass the observability mask: target sunlit, ≥ 40° from the Sun, ≥ 5° above the Earth limb, rate ≤ 1°/s, range ≤ 4,000 km (LEO) / 10,000 km (SLR). 40 paired draws per row. Fitted in every row: latency, drift, pointing as stated, and per-target RTN orbit offsets with the class prior. σ_latency is a Cramér–Rao bound for this model.

Noise: 0.2″ centroid per endpoint; 0.1″ plate solution per frame when stars are usable, otherwise 5″ per-frame attitude knowledge. In rate-track mode, stars are usable only if their trail (target rate × exposure) is ≤ 10″.

## Findings

1. **Track sidereal and fit the streak endpoints.** For LEO targets, sidereal tracking gives 26× lower σ_latency than rate tracking (27 µs vs 699 µs median). In rate tracking only 8% of LEO frames keep usable stars.
2. **Rate tracking sets a pointing-stability requirement.** For a median σ_latency ≤ 1 ms the pass-to-pass pointing must be stable to ≤ 1″; for ≤ 100 µs, none of the tested values (smallest 0.1″). With unconstrained per-pass pointing the median is 10.6 ms.
3. **Target orbits must be precise and stable.** With orbit errors independent per pass, TLE-class orbits give 1,962 µs against 27 µs for laser-ranging-grade orbits (72×). Precise products cost almost nothing relative to perfect orbits (27 µs vs 27 µs).
4. **GNSS targets help only when they rescue the plate solve.** Seen from LEO they move several times slower than LEO targets, so each frame carries less timing signal: GNSS ×3 in sidereal mode gives 189 µs against 27 µs for LEO ×3. In rate tracking their stars stay usable (59% of frames), so replacing one of three LEO targets with a GNSS satellite lowers the rate-track median from 1,552 µs to 1,001 µs.

## 1. Sensor mode

| configuration | plate-solved frames | σ_latency median (µs) | p10 | p90 | σ_exposure median (µs) |
|---|---|---|---|---|---|
| LEO ×3, rate track, 0.1 s | 8% | 699.5 | 511.5 | 1,093.1 | — |
| LEO ×3, sidereal, 0.1 s streak | 100% | 27.3 | 18.6 | 33.2 | 31.2 |
| LEO ×3, sidereal, 0.5 s streak | 100% | 27.3 | 18.6 | 33.2 | 31.2 |
| GNSS ×3, rate track, 0.1 s | 59% | 363.0 | 227.8 | 767.1 | — |
| GNSS ×3, sidereal, 0.5 s streak | 100% | 188.7 | 166.8 | 233.1 | 229.2 |

In rate tracking, stars trail at the target's apparent rate. A frame whose star trail exceeds 10″ has no plate solve and depends on the 5″ attitude solution and the misalignment model. Sidereal tracking keeps the stars as points, measures the target against them in every frame, and estimates the exposure-duration error from the two streak endpoints. Exposure length does not change σ_latency here because endpoint noise is held at 0.2″; in practice a longer streak spreads the target's light and degrades the endpoint centroid, which this model does not include.

## 2. Pointing stability (rate track, LEO ×3, frames not plate-solved)

| configuration | plate-solved frames | σ_latency median (µs) | p10 | p90 |
|---|---|---|---|---|
| constant over campaign | 8% | 699.5 | 511.5 | 1,093.1 |
| constant + once-per-orbit (10″ prior) | 8% | 814.1 | 599.0 | 1,411.2 |
| per-pass, stability 0.1″ | 8% | 701.6 | 513.3 | 1,097.4 |
| per-pass, stability 0.3″ | 8% | 718.3 | 522.6 | 1,131.4 |
| per-pass, stability 1″ | 8% | 887.0 | 614.9 | 1,462.1 |
| per-pass, stability 3″ | 8% | 1,552.0 | 936.5 | 3,056.6 |
| per-pass, stability 10″ | 8% | 3,009.7 | 1,398.2 | 7,616.9 |
| per-pass, unconstrained | 8% | 10.6 ms | 1,886.9 | 45.2 ms |
| reference: sidereal 0.5 s (plate-solved) | 100% | 27.3 | 18.6 | 33.2 |

## 3. Target orbit quality (sidereal 0.5 s, LEO ×3, plate-solved)

| configuration | plate-solved frames | σ_latency median (µs) | p10 | p90 |
|---|---|---|---|---|
| slr-precise (along-track 0.02 m), constant per target | 100% | 27.2 | 18.1 | 33.0 |
| slr-precise (along-track 0.02 m), independent per pass | 100% | 27.2 | 18.1 | 32.9 |
| gnss-igs (along-track 0.025 m), constant per target | 100% | 27.2 | 18.2 | 33.0 |
| gnss-igs (along-track 0.025 m), independent per pass | 100% | 27.2 | 18.2 | 33.0 |
| leo-pod (along-track 0.05 m), constant per target | 100% | 27.3 | 18.6 | 33.2 |
| leo-pod (along-track 0.05 m), independent per pass | 100% | 27.3 | 18.5 | 33.2 |
| slr-cpf (along-track 10 m), constant per target | 100% | 64.0 | 43.5 | 97.4 |
| slr-cpf (along-track 10 m), independent per pass | 100% | 134.9 | 100.1 | 182.5 |
| tle (along-track 1000 m), constant per target | 100% | 69.1 | 47.1 | 109.3 |
| tle (along-track 1000 m), independent per pass | 100% | 1,961.6 | 1,349.0 | 2,563.6 |
| orbits treated as perfect (Phase 1 assumption) | 100% | 27.1 | 18.1 | 32.9 |

How the orbit error is modelled matters as much as its size. Within one 60 s arc a free RTN offset can absorb any constant relative-position shift, including the observer's own timing signature, so an error that is independent per pass leaves only the curvature of each arc to carry the latency. A constant offset per target is separable across passes days apart because the RTN frame rotates relative to the observer. Errors in precise products are small and slowly varying (closer to the first case); TLE and prediction errors grow along-track and differ from pass to pass (the second case). Calibration targets therefore need precise orbits from laser ranging or GNSS POD.

## 4. Target mix

| configuration | plate-solved frames | σ_latency median (µs) | p10 | p90 |
|---|---|---|---|---|
| LEO ×3, rate track, 3″/pass | 8% | 1,552.0 | 936.5 | 3,056.6 |
| LEO ×3, sidereal 0.5 s | 100% | 27.3 | 18.6 | 33.2 |
| SLR ×3, rate track, 3″/pass | 2% | 2,686.2 | 1,252.0 | 6,444.2 |
| SLR ×3, sidereal 0.5 s | 100% | 27.6 | 16.3 | 44.2 |
| GNSS ×3, rate track, 3″/pass | 59% | 363.0 | 227.8 | 774.9 |
| GNSS ×3, sidereal 0.5 s | 100% | 188.7 | 166.8 | 233.1 |
| LEO ×2 + GNSS ×1, rate track, 3″/pass | 22% | 1,000.6 | 377.2 | 3,025.2 |
| LEO ×2 + GNSS ×1, sidereal 0.5 s | 100% | 35.5 | 21.8 | 54.3 |
| LEO + SLR + GNSS, rate track, 3″/pass | 24% | 641.0 | 360.7 | 4,098.4 |
| LEO + SLR + GNSS, sidereal 0.5 s | 100% | 40.3 | 23.2 | 64.0 |

SLR targets take the `slr-precise` prior here: the CPF predictions supply the geometry, and a real calibration would use the post-fit laser-ranging orbit. Rate-track rows assume 3″ pass-to-pass pointing stability.

## Reading

- These are formal bounds. They assume white noise, the stated priors and correct models. Use them to rank designs and set requirements, not as accuracy claims.
- Not modelled: target brightness and detection probability, star density at the limiting magnitude, attitude error correlated across frames, lens distortion, and target orbit errors that vary within an arc.
- Orbit priors are class assumptions (`leo_obs/targets.py`); replace them with the actual product accuracy.
