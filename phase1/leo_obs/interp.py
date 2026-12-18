"""Lagrange interpolation for position-only orbit products.

GNSS SP3 files (15 min cadence) and ILRS CPF predictions (30-900 s) carry
positions only.  A cubic spline at a 15 min step is metres off; the standard
practice for these products is a sliding high-order Lagrange polynomial, which
is what this module provides.  Interpolation happens in GCRS, after a one-off
ITRS -> GCRS rotation of the nodes, because the inertial orbit is smooth while
the Earth-fixed one is not.

Unlike the spline fallback in :class:`~leo_obs.orbits.Sp3Ephemeris`, this
interpolant refuses to extrapolate and refuses to bridge a gap in the record.
"""

from __future__ import annotations

import numpy as np

from .frames import itrs_to_gcrs
from .sp3 import Sp3Data


class LagrangeEphemeris:
    """Sliding-window Lagrange interpolant of a position-only record."""

    def __init__(
        self,
        data: Sp3Data,
        order: int = 10,
        to_gcrs: bool = True,
        max_gap_factor: float = 1.5,
    ):
        if order < 3:
            raise ValueError("order must be at least 3")
        self.sat_id = data.sat_id
        self.t = np.asarray(data.times, dtype=float)
        if len(self.t) < order + 1:
            raise ValueError(
                f"{data.sat_id}: {len(self.t)} epochs, need {order + 1} for order {order}"
            )
        pos = np.asarray(data.pos_ecef, dtype=float)
        self.r = itrs_to_gcrs(pos, None, self.t)[0] if to_gcrs else pos
        self.npts = order + 1
        steps = np.diff(self.t)
        self.cadence = float(np.median(steps))
        self._gap_after = steps > max_gap_factor * self.cadence

        n = self.npts
        eye = np.eye(n, dtype=bool)
        self._mask_l = eye                                    # [j, p]: p == j
        self._mask_dl = eye[:, None, :] | eye[None, :, :]     # [j, m, p]: p == j or p == m
        self._grid = np.arange(n, dtype=float) - n // 2
        gm = self._grid[:, None] - self._grid[None, :]
        np.fill_diagonal(gm, 1.0)
        self._grid_denom = gm.prod(axis=1)

    # -- internals ---------------------------------------------------------
    def _window(self, t: float) -> int:
        if t < self.t[0] or t > self.t[-1]:
            raise ValueError(
                f"epoch {t} outside orbit coverage [{self.t[0]}, {self.t[-1]}]"
            )
        i = int(np.searchsorted(self.t, t))
        start = min(max(i - self.npts // 2, 0), len(self.t) - self.npts)
        if np.any(self._gap_after[start : start + self.npts - 1]):
            raise ValueError(f"epoch {t} falls in an ephemeris gap")
        return start

    def _weights(self, x: np.ndarray, nodes: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """Lagrange basis values and derivatives at ``x`` (normalised units)."""
        n = self.npts
        diff = x - nodes                                      # (n,)
        if np.all(np.abs(nodes - self._grid) < 1e-9):
            denom = self._grid_denom                          # uniform window
        else:
            denom_m = nodes[:, None] - nodes[None, :]
            np.fill_diagonal(denom_m, 1.0)
            denom = denom_m.prod(axis=1)                      # (n,)

        if np.min(np.abs(diff)) > 1e-6:
            # O(n) form: l_j = prod(diff) / (diff_j denom_j),
            # l_j' = l_j * sum_{m != j} 1 / diff_m.
            inv = 1.0 / diff
            l = np.prod(diff) * inv / denom
            return l, l * (inv.sum() - inv)

        # At (or within 1e-6 node spacings of) a node: exact product form.
        a = np.where(self._mask_l, 1.0, np.broadcast_to(diff, (n, n)))
        l = a.prod(axis=1) / denom

        b = np.where(self._mask_dl, 1.0, np.broadcast_to(diff, (n, n, n)))
        p = b.prod(axis=2)                                    # (j, m)
        np.fill_diagonal(p, 0.0)
        dl = p.sum(axis=1) / denom
        return l, dl

    # -- public ------------------------------------------------------------
    def state(self, t: float) -> tuple[np.ndarray, np.ndarray]:
        t = float(t)
        s = self._window(t)
        ts = self.t[s : s + self.npts]
        t_mid = ts[self.npts // 2]
        h = self.cadence
        l, dl = self._weights(np.array((t - t_mid) / h), (ts - t_mid) / h)
        rs = self.r[s : s + self.npts]
        return l @ rs, (dl @ rs) / h

    def state_many(self, ts: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        ts = np.atleast_1d(ts)
        rs, vs = zip(*(self.state(float(t)) for t in ts))
        return np.array(rs), np.array(vs)

    def positions_many(self, ts: np.ndarray) -> np.ndarray:
        """Vectorised positions, for visibility sampling over long windows."""
        ts = np.atleast_1d(np.asarray(ts, dtype=float))
        if ts.min() < self.t[0] or ts.max() > self.t[-1]:
            raise ValueError("sample times outside orbit coverage")
        n = self.npts
        i = np.searchsorted(self.t, ts)
        start = np.clip(i - n // 2, 0, len(self.t) - n)
        idx = start[:, None] + np.arange(n)[None, :]          # (N, n)
        if self._gap_after.any():
            gap = self._gap_after[np.minimum(idx[:, :-1], len(self._gap_after) - 1)]
            if gap.any():
                raise ValueError("sample window spans an ephemeris gap")
        nodes = self.t[idx]
        t_mid = nodes[:, n // 2]
        h = self.cadence
        x = ((ts - t_mid) / h)[:, None]
        xn = (nodes - t_mid[:, None]) / h                     # (N, n)
        diff = x - xn
        denom_m = xn[:, :, None] - xn[:, None, :]
        denom_m[:, np.arange(n), np.arange(n)] = 1.0
        denom = denom_m.prod(axis=2)
        a = np.where(self._mask_l[None], 1.0, diff[:, None, :])
        l = a.prod(axis=2) / denom                            # (N, n)
        return np.einsum("ij,ijk->ik", l, self.r[idx])
