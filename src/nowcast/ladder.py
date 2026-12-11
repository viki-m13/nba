"""Per-game rung probability grids from recorded top-of-book + implied-location series."""
import numpy as np, pandas as pd, data, os, pickle
GRID_MS = 100
MAXSPR = 0.06

def rungs(g):
    out = []
    for m in g["markets"]:
        typ = m["market_type"]; half = 1 if typ.startswith("1h") else 0
        base = typ.replace("1h_", "")
        home_yes = (m["yes_team"] == g["home"]) if m["yes_team"] else None
        if base == "moneyline": thr, flip = 0.0, (not home_yes)
        elif base == "spread":
            L = m["line"]
            if home_yes: thr, flip = -L, False
            else: thr, flip = L, True
        else: thr, flip = float(m["line"]), False
        out.append(dict(mid=m["market_id"], typ=typ, kind=("T" if base == "total" else "M"), half=half, thr=thr, flip=flip,
                        yi=data.TI[m["yes_token"]], ni=data.TI[m["no_token"]]))
    return out

def grid_for(g, tob, t0, t1):
    tg = np.arange(t0, t1, GRID_MS, dtype=np.int64)
    R = rungs(g); P = np.full((len(R), len(tg)), np.nan, np.float32)
    for k, r in enumerate(R):
        a = tob.get(r["yi"])
        if a is None: continue
        i = np.searchsorted(a["t"], tg, side="right") - 1
        ok = i >= 0; ii = np.clip(i, 0, None)
        b, s = a["bid"][ii], a["ask"][ii]
        v = ok & ~np.isnan(b) & ~np.isnan(s) & ((s - b) <= MAXSPR)
        m = np.where(v, (b + s) / 2, np.nan)
        P[k] = (1 - m if r["flip"] else m).astype(np.float32)
    return tg, R, P

def crossing(P, thr, level=0.5):
    """Interpolated thr at which P(stat>thr)=level for each column of P (rows = rungs sorted by thr).  NaN where undetermined."""
    o = np.argsort(thr, kind="stable"); T = np.asarray(thr)[o]; X = P[o].astype(np.float64)
    # forward-fill NaNs over time per rung is done by caller.
    n = X.shape[1]; res = np.full(n, np.nan)
    above = X > level    # P > level -> rung thr below the median
    # last rung (largest thr) with P>level, and first rung with P<=level after it; assume monotone, use counts
    valid = ~np.isnan(X)
    cnt = (above & valid).sum(0)          # number of rungs with P>level
    c = cnt
    ok = (c > 0) & (c < len(T))
    j = np.where(ok, c, 1)
    lo, hi = j - 1, j
    cols = np.arange(n)
    xl, xh = X[lo, cols], X[hi, cols]; tl, th = T[lo], T[hi]
    f = (xl - level) / np.where(xl - xh == 0, np.nan, xl - xh)
    res = np.where(ok, tl + f * (th - tl), np.nan)
    return res

from scipy.special import ndtri
from scipy.stats import norm

def ffill_limit(P, limit):
    """forward-fill NaN along axis 1, at most `limit` columns."""
    P = P.copy(); n = P.shape[1]
    for k in range(len(P)):
        x = P[k]; ok = ~np.isnan(x)
        idx = np.where(ok, np.arange(n), -10**9); np.maximum.accumulate(idx, out=idx)
        age = np.arange(n) - idx
        good = (idx >= 0) & (age <= limit)
        P[k] = np.where(good, x[np.clip(idx, 0, None)], np.nan)
    return P

def probit_center(P, thr, lo=0.08, hi=0.92):
    """WLS probit fit z = a + b*thr per column.  returns center (=-a/b), sigma (=-1/b), n_rungs."""
    thr = np.asarray(thr, float)[:, None]
    ok = ~np.isnan(P) & (P > lo) & (P < hi)
    Pc = np.where(ok, P, 0.5).astype(np.float64); z = ndtri(Pc); w = np.where(ok, norm.pdf(z) ** 2, 0.0)
    Sw = w.sum(0); Swx = (w * thr).sum(0); Swz = (w * z).sum(0); Swxx = (w * thr * thr).sum(0); Swxz = (w * thr * z).sum(0)
    den = Sw * Swxx - Swx ** 2
    n = ok.sum(0)
    with np.errstate(all="ignore"):
        b = (Sw * Swxz - Swx * Swz) / den; a = (Swz - b * Swx) / Sw
        cen = -a / b; sig = -1.0 / b
    bad = (n < 3) | ~(b < 0) | ~np.isfinite(cen) | (den < 1e-9)
    cen[bad] = np.nan; sig[bad] = np.nan
    return cen, sig, n
