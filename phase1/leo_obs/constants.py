"""Physical constants and explicit Phase 1 assumptions.

Anything in this file that is *not* a fundamental constant is an assumption.
It is collected here (rather than buried in code) so the writeup can cite each
one as an explicit assumption instead of a hidden default.
"""

from __future__ import annotations

import math

# --- fundamental ------------------------------------------------------------
C_LIGHT = 299_792_458.0                      # m / s
ARCSEC = math.pi / (180.0 * 3600.0)          # rad per arcsecond
DEG = math.pi / 180.0

# --- Earth (WGS-84 / EGM) ---------------------------------------------------
WGS84_A = 6_378_137.0                        # m, semi-major axis
WGS84_F = 1.0 / 298.257_223_563
WGS84_B = WGS84_A * (1.0 - WGS84_F)
MU_EARTH = 3.986_004_418e14                  # m^3 / s^2
OMEGA_EARTH = 7.292_115_0e-5                 # rad / s, sidereal rotation rate

# --- Phase 1 instrument / model ASSUMPTIONS ---------------------------------
# Centroid noise per axis (1 sigma). Swept in the noise study; the default is
# an optimistic-but-plausible value for a bright streak centroid.
DEFAULT_SIGMA_CENTROID_ARCSEC = 0.20
# Representative exposure; only used for context in reports, not in the
# measurement-level model.
DEFAULT_EXPOSURE_S = 0.10
# Injected own-position error magnitude (1 sigma, per axis). This is an
# ASSUMPTION, not a measured quantity; it is logged here so the writeup can
# state it explicitly alongside the centroid-noise assumption.
DEFAULT_OWN_POSITION_SIGMA_M = 5.0

# Parameter scales used only to make the Fisher condition number unit-invariant
# (the raw condition number depends on whether time is in seconds or angles in
# radians, which makes it meaningless on its own).
FISHER_SCALE = (1.0e-3, 1.0e-6, 1.0e-6)      # 1 ms, 0.2 arcsec, 0.2 arcsec

# --- shared sweep / study defaults ------------------------------------------
# These were previously re-typed in sweep.py and each tool.  Keeping them here
# means the synthetic sweep and the real-observer studies cannot silently
# diverge.  They are study design choices, not physical constants.
DEFAULT_PASS_DT_S = 30.0          # coarse pass-search step
DEFAULT_PASS_R_MAX_M = 4.0e6      # closest-approach acceptance radius (4000 km)
DEFAULT_CAMPAIGN_DAYS = 30.0      # synthetic search window
DEFAULT_TARGET_ALT_KM = 800.0     # controlled-study target altitude
DEFAULT_TARGET_RAANS_DEG = (40.0, 100.0, 160.0)

# Inclination sets used by the controlled studies.  Ordered (label, inclinations)
# so callers that need a subset can filter without re-typing the numbers.
INCLINATION_SETS = (
    ("all 98.6", (98.6, 98.6, 98.6)),
    ("98.6 / 85 / 70", (98.6, 85.0, 70.0)),
    ("98.6 / 70 / 50", (98.6, 70.0, 50.0)),
    ("98.6 / 60 / 20", (98.6, 60.0, 20.0)),
)
