# Data manifest

The recorded results in `phase1/results/` were produced from the orbit products
listed here. The products themselves are **not** committed to the repository:
they are large, they are third-party, and one source requires an account.

To reproduce the real-observer results, place the files in `campaign_data/` (the
default path used by the tools) and pass that directory with `--observer`.

---

## Sentinel-3A precise orbits (primary observer)

Source: **Copernicus Data Space Ecosystem**, product type
`S3A_OPER_AUX_POEORB_POD_`. A free account is required.

Six consecutive daily products, spanning 2026-10-28 21:59:42 to
2026-11-03 23:59:42 UTC (6.08 days, 52,561 epochs at 10 s):

| # | filename | validity start (UTC) | validity end (UTC) |
|---|---|---|---|
| 1 | `S3A_OPER_AUX_POEORB_POD__20261123T074830_V20261028T215942_20261029T235942_DGNS.EOF` | 2026-10-28T21:59:42 | 2026-10-29T23:59:42 |
| 2 | `S3A_OPER_AUX_POEORB_POD__20261124T074955_V20261029T215942_20261030T235942_DGNS.EOF` | 2026-10-29T21:59:42 | 2026-10-30T23:59:42 |
| 3 | `S3A_OPER_AUX_POEORB_POD__20261125T075010_V20261030T215942_20261031T235942_DGNS.EOF` | 2026-10-30T21:59:42 | 2026-10-31T23:59:42 |
| 4 | `S3A_OPER_AUX_POEORB_POD__20261126T074926_V20261031T215942_20261101T235942_DGNS.EOF` | 2026-10-31T21:59:42 | 2026-11-01T23:59:42 |
| 5 | `S3A_OPER_AUX_POEORB_POD__20261127T074925_V20261101T215942_20261102T235942_DGNS.EOF` | 2026-11-01T21:59:42 | 2026-11-02T23:59:42 |
| 6 | `S3A_OPER_AUX_POEORB_POD__20261128T074932_V20261102T215942_20261103T235942_DGNS.EOF` | 2026-11-02T21:59:42 | 2026-11-03T23:59:42 |

Used by:
- `phase1/results/real_observer_s3a.md` (single-pass gate and controlled spread)
- `phase1/results/pass_selection_study_s3a.md` (40-draw pass distribution)
- `phase1/results/window_vs_spread_study_s3a.md` (span control)

---

## CryoSat-2 precise orbits (secondary observer)

Source: **ESA Navigation Support Office**. No login required.

- Product: `261004.cs2.v4.sp3.gz`
- URL: <https://navigation-office.esa.int/products/cryosat2/261004.cs2.v4.sp3.gz>

Used by:
- `phase1/results/real_observer_cryosat2.md` (first real-observer proxy)

---

## Synthetic targets

The target satellites in the sweeps and in the real-observer runs are synthetic
circular orbits generated in code (`phase1/leo_obs/orbits.py`), not real
ephemerides. This is a deliberate simplification so that inclination, range and
relative velocity can be varied independently. It is also the main external
validity limitation of the recorded numbers: only the observer side of every
real-observer result is real data.

---

## Track B target ephemerides (acquired 2026-12-01)

`phase1/tools/track_b.py` needs precise orbits covering the whole Sentinel-3A
window (2026-10-28 21:59:42 to 2026-11-03 23:59:42 UTC) for the pre-registered
candidates, in this order: Sentinel-3B, Sentinel-6A, CryoSat-2, Jason-3,
Swarm-A, Swarm-B. Every candidate must be either supplied (`--target`) or
declared unavailable with a reason (`--unavailable`), and the reason is written
into `results/track_b.md`.

| candidate | source | status |
|---|---|---|
| Sentinel-3B | Copernicus Data Space, `S3B_OPER_AUX_POEORB` | acquired, but not a valid target: shares the observer's orbital plane, so no pass is ever within `r_max` |
| Sentinel-6A | Copernicus Data Space POD products, or CDDIS | unavailable: no account; archive product is not SP3/EOF |
| CryoSat-2 | ESA Navigation Support Office SP3 (`L12`) | **acquired** |
| Jason-3 | CDDIS / IDS orbit products | unavailable: no Earthdata account |
| Swarm-A | ESA Navigation Support Office SP3 (`L47`) | **acquired** |
| Swarm-B | ESA Navigation Support Office SP3 (`L48`) | **acquired** |

Three targets have full coverage (CryoSat-2, Swarm-A, Swarm-B), above the
pre-registered minimum of two. Sentinel-3B is excluded on geometry, not on its
correlation: Sentinel-3A and Sentinel-3B fly the same orbital plane about 138°
apart, so their separation is never below roughly 13,400 km and no pass exists
under `r_max = 4000 km`. That exclusion was decided from the orbits alone,
before any correlation was computed, and is recorded in `results/track_b.md`.

### Sentinel-3B (acquired; not a valid target, satellite ID `S3B`)

Kept for the record: it is a valid ephemeris but can never produce a pass
against Sentinel-3A, because both spacecraft share one orbital plane.

Eight daily EOF products, 10 s cadence, 69,841 epochs, covering
2026-10-27 21:59:42 to 2026-11-04 23:59:42 UTC. The 2026-10-27 product is the
lead-in that satisfies the 60 s pre-window interpolation margin.

```
1ad0ec23ed76d06341a410f8958b7473ad845497613cc5de25ada7e8ff4843d3  S3B_OPER_AUX_POEORB_POD__20261122T080439_V20261027T215942_20261028T235942_DGNS.EOF
8b402d9cbb439f4c1d32944c1dfc1ad152482e1a72806430a0ec65dda2bdca1a  S3B_OPER_AUX_POEORB_POD__20261123T080340_V20261028T215942_20261029T235942_DGNS.EOF
34a973bee94cbff3f9e3483ebbc1335423d71e2c92dc0b9326f735f36a163f7b  S3B_OPER_AUX_POEORB_POD__20261124T080445_V20261029T215942_20261030T235942_DGNS.EOF
cce94d184372dfaa5279175385cc62392289c7876d881ccf26361b768d72536f  S3B_OPER_AUX_POEORB_POD__20261125T080447_V20261030T215942_20261031T235942_DGNS.EOF
52850e7b1034e07be77083de012f31ed4e81791cde4a32e0fe63fbaae3837bac  S3B_OPER_AUX_POEORB_POD__20261126T080444_V20261031T215942_20261101T235942_DGNS.EOF
a9744e02e85640d51a95fc4739e08a7b3f2095e050b63b47920ff90679c36348  S3B_OPER_AUX_POEORB_POD__20261127T080439_V20261101T215942_20261102T235942_DGNS.EOF
fc9e5f082c5c2c3a012932b3076a0264adf1bc356667a9ed2df9a4abda772405  S3B_OPER_AUX_POEORB_POD__20261128T080433_V20261102T215942_20261103T235942_DGNS.EOF
c3e9dbdde719aeb29cf73d644b18ea5984e51c226c41550ea89e5a2b1abc5b68  S3B_OPER_AUX_POEORB_POD__20261129T080439_V20261103T215942_20261104T235942_DGNS.EOF
```

### CryoSat-2 (target, satellite ID `L12`)

Eight daily SP3 files, 60 s cadence, 11,541 epochs, covering
2026-10-27 23:49:42 to 2026-11-05 00:09:42 UTC.

```
c2fd2939cf0acf6978d11715ac87d90ce17d2a551d4e0dd8b685fd8129be2c83  261028.cs2.v4.sp3.gz
f2e08ad41ca92187cec38f84a7f9f303d03bab8090c9830deb2a1941d3c8d448  261029.cs2.v4.sp3.gz
ec693a2e7a1de7d0ad1b1eabd6ed3a431d8d4ebf1568e760f1f23bdf9d91b5a8  261030.cs2.v4.sp3.gz
2bddbaf89385b5d3743698e7a3c97d9a258d4b8e18e51c5775ccf6e0cee3bf2f  261031.cs2.v4.sp3.gz
9493673da2022bb6492aac5b7ae2cc36531a5ad46cd8be9feb4b124315ac9e41  261101.cs2.v4.sp3.gz
f60a01fd1544c12df4767dd37b4e166ce989cb1b0abb63d8d9c164cdb8aeded3  261102.cs2.v4.sp3.gz
e1d0d98e98ac092e3928b9b92720653b0c3a3357c2b46296ba4b8c0f7320f63a  261103.cs2.v4.sp3.gz
04e674f46302e073cf5f6deece0e05f70d8b6113235e140bef33035b478d4199  261104.cs2.v4.sp3.gz
```

### Swarm-A and Swarm-B (targets, satellite IDs `L47` and `L48`)

Ten daily ESOC SP3 files each, 30 s cadence, 28,801 epochs per satellite,
covering 2026-10-26 23:59 to 2026-11-05 23:59 UTC. The Swarm dissemination
archive stopped at 2026-10-06, but the Navigation Support Office series runs
later and covers the window.

```
3f48c20fcf2958a60f665591d39f75b56724945a39381e6baccb8570a7aa3802  swarm-a/SWRAesoc24422.sp3.gz
1319a9349714ea419426cd9a6c4bce254b21470e5241873e739fd39a525c1d4a  swarm-a/SWRAesoc24423.sp3.gz
f7f8db7879050c44f9d0c2c457b84a4fd3ced13cc29abb122cc82662e14f0b3b  swarm-a/SWRAesoc24424.sp3.gz
ac8506fa2088d0380cc41573cc02ebca41ad98188b71dde6ee4f276ce4e30965  swarm-a/SWRAesoc24425.sp3.gz
bc0c86a97d991ee76e18903aef7ae5a81bbe8e686013062c7332042379a7acdf  swarm-a/SWRAesoc24426.sp3.gz
fefeae7658bde1ea5c979cc8b9aafae6898022dd0a977b8f3a1ba71951bc6ab5  swarm-a/SWRAesoc24430.sp3.gz
0506251810acddda3d03ee04d7cf63c196b362a2c834c378de96543c1a0ece65  swarm-a/SWRAesoc24431.sp3.gz
a541512386849f050b9dca150779982f0dc30a72bca64e1f141961b0c5fd40c8  swarm-a/SWRAesoc24432.sp3.gz
870a9cef1852f35050a4bf41c2160d5ca0bb00a622c00aaea62bbc5a523b9eae  swarm-a/SWRAesoc24433.sp3.gz
1327af610ef1f066c13f031e427ea9123b0a7bf75bbdefbc0b4f263df9411e27  swarm-a/SWRAesoc24434.sp3.gz
eb37dc006a8246ca90abe57624e35fce771c563a20b7fb9e1283ba88012bedfb  swarm-b/SWRBesoc24422.sp3.gz
47358cf04502347bd9cb6422d01062ecb6ccaccfee5000ca308d104b44903927  swarm-b/SWRBesoc24423.sp3.gz
8c495bed85807d88b87dd5f02166a83244d1ce0bdbd5359492207bcff7315379  swarm-b/SWRBesoc24424.sp3.gz
dde19fee14c423d4d34a5f3236e2ec0f7e8b8ec355f4fb6d00a9e9d934f4ca47  swarm-b/SWRBesoc24425.sp3.gz
c14afe3e45e8efb282ea673138197355788c70357c3dd16a2fc1c8e3012dcd58  swarm-b/SWRBesoc24426.sp3.gz
73a230c8d7ee67900d6138a1115f3dae4ec879e6ea492ff4abf579d77b65f844  swarm-b/SWRBesoc24430.sp3.gz
ed5635bd1644584dc75138dc9d654747d6849e3c508157ec1c8fffcb00c633e4  swarm-b/SWRBesoc24431.sp3.gz
d670ba10dba659ea317e0e80ad74f4698c2ce3169554f78dc9b4c18079974271  swarm-b/SWRBesoc24432.sp3.gz
e3f2936af6bbd1b0d496d55b7dee8bbe26077f7681aea82f7b120672d3ae2c67  swarm-b/SWRBesoc24433.sp3.gz
9fc0a700010c84cd29855b561dd870a829d01e2cc973adad4c9f12440c789a09  swarm-b/SWRBesoc24434.sp3.gz
```

These are the same hashes recorded in the run record at the top of
`results/track_b.md`.

---

## Calibration study targets (acquired 2026-12-18)

Used by `phase1/tools/calibration_study.py` and `phase1/tools/ground_validation.py`.
Place them in `campaign_data/slr/` and `campaign_data/gnss/`. The LEO targets
are the Track B files above (`campaign_data/track_b/`).

### Laser-ranging targets: ILRS CPF predictions

Source: **EUROLAS Data Center (DGFI-TUM)**, no login required,
`https://edc.dgfi.tum.de/pub/slr/cpf_predicts_v2/2026/<target>/`.
One DGF prediction per target, issued 2026-10-28, valid 2026-10-28 00:00 to
2026-11-04 00:00 UTC, position-only, 30-120 s cadence.

These are **predictions** (metre-level along-track). They supply the geometry
only. Where the study assumes calibration-grade orbits (`slr-precise`), a real
campaign would use the post-fit laser-ranging orbit for the same arcs.

```
22a851981bbf8ad5681a2ece1788c769d616c7e7ae3452006b61289041dc24d3  ajisai_cpf_261028_30101.dgf
95d225b559a01cbc56deb3bbb8126776c536d2b5e8d44d26a87b4f853ad7fbf3  etalon1_cpf_261028_30101.dgf
086a880efeed569083d3f744f3038bc0d43c95cc73b5734dc99391cc82a92812  etalon2_cpf_261028_30101.dgf
bf2b263c165dba9ca31a93ef0ae9c2a796f538b46351da6a96399c6b07f2c582  lageos1_cpf_261028_30101.dgf
de6ec7b2aa1e1e0ab5c48a73e81f9fac38cb75c8022542c3ed42d1247bcbe776  lageos2_cpf_261028_30101.dgf
9c61d814f5f6a3fe6a8560efe74855b12109376fdbe8035e0163cd5f82d43335  lares2_cpf_261028_30101.dgf
27b66d2880d7df97bd60119e86803e4f7d529faf0e773f8e9e7ffc7c6aea2fdb  lares_cpf_261028_30101.dgf
1b8162a7d9ef7311553f01e5c50c11f45e1d6ff4d4bfdade60b6169d57a56d6a  larets_cpf_261028_30101.dgf
39ce20d9556f7237ef105c1ad644caeb22e996238bbabc2e6cdef9b118be7784  starlette_cpf_261028_30101.dgf
fa9ca4a1601d8b699462833aa7dff9b5bcd205f4520372b4cf3e424a0c0cb066  stella_cpf_261028_30101.dgf
```

### GPS: IGS rapid orbits

Source: **BKG IGS data centre**, no login required,
`https://igs.bkg.bund.de/root_ftp/IGS/products/<gps week>/`. Combined rapid
orbits (`IGS0OPSRAP`), 15 min cadence, GPS satellites G01-G32, DOY 301-308
(2026-10-28 to 2026-11-04). Final orbits were not yet published for the window.

```
5ef8a9a95d7ed5a235698d52721f54cc171b5f684eafcc1e5cd7c643a8e1e425  IGS0OPSRAP_20263010000_01D_15M_ORB.SP3.gz
d94c764f17e3dd86a59d04b387b9d02a2189b672b7bc621f3e72c7fd51673966  IGS0OPSRAP_20263020000_01D_15M_ORB.SP3.gz
c62a816d3c21741a9a737d78310eadabc1c59f8975d27cd0b7c723e72f4284b1  IGS0OPSRAP_20263030000_01D_15M_ORB.SP3.gz
4a4c3be9c76f8bbc95a11651a9fb9799e1d7aa902085740a718428d505ce78bd  IGS0OPSRAP_20263040000_01D_15M_ORB.SP3.gz
dc4d47189b6bf566e09613736e6ca94c54c017119d431275646df48ce33d6f60  IGS0OPSRAP_20263050000_01D_15M_ORB.SP3.gz
3981477c9c9c102ba4c03bc6666cf42d3d797019f687d29d1c804c4ed38b490b  IGS0OPSRAP_20263060000_01D_15M_ORB.SP3.gz
99a9dd75532fabb07b631467d58fcd45f6f6acd498ecae4247d5a507a1db3263  IGS0OPSRAP_20263070000_01D_15M_ORB.SP3.gz
89e85d3924faf4ba7622a9886f927d68f67a11a82cd46e820e1cfc2b5d960bfc  IGS0OPSRAP_20263080000_01D_15M_ORB.SP3.gz
```

Parsed orbits are cached under `campaign_data/.cache/` when `--cache` is
passed. The cache key includes each file's name, size and mtime.
