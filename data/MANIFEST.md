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

## Track B target ephemerides (not yet acquired)

`phase1/tools/track_b.py` needs precise orbits covering the whole Sentinel-3A
window (2026-10-28 21:59:42 to 2026-11-03 23:59:42 UTC) for the pre-registered
candidates, in this order: Sentinel-3B, Sentinel-6A, CryoSat-2, Jason-3,
Swarm-A, Swarm-B. Every candidate must be either supplied (`--target`) or
declared unavailable with a reason (`--unavailable`), and the reason is written
into `results/track_b.md`.

| candidate | likely source | access |
|---|---|---|
| Sentinel-3B | Copernicus Data Space, `S3B_OPER_AUX_POEORB` | free account |
| Sentinel-6A | Copernicus Data Space POD products, or CDDIS | account |
| CryoSat-2 | ESA Navigation Support Office SP3 (`L12`) | anonymous |
| Jason-3 | CDDIS / IDS orbit products | Earthdata account |
| Swarm-A, Swarm-B | ESA Navigation Support Office or Swarm dissemination server | anonymous / free account |

Record each file's name and SHA-256 here when it is acquired. The run record at
the top of `results/track_b.md` lists the same hashes.
