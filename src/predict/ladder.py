"""Leave-one-out ladder consistency: for each game x decision time, fit probit(p_k) = a + b*x_k across the OTHER priced lines (weights min(n,10)),
return the ladder-implied prob for line k.  Uses ONLY same-time prices of other lines (no outcomes, no external info)."""
import numpy as np, pandas as pd
from scipy.stats import norm


def loo_ladder(df, xcol, pcol='price', wcol='n', pmin=0.05, pmax=0.95, min_lines=4):
    """df: rows of one (game, decision) group. returns array of ladder probs (NaN if not enough lines)."""
    p = df[pcol].values.astype(float); x = df[xcol].values.astype(float); w = np.minimum(df[wcol].values.astype(float), 10.0)
    ok = (p >= pmin) & (p <= pmax) & ~np.isnan(p)
    out = np.full(len(df), np.nan)
    if ok.sum() < min_lines: return out
    y = norm.ppf(np.clip(p, 1e-3, 1 - 1e-3)); w = np.where(ok, w, 0.0)
    Sw, Sx, Sy, Sxx, Sxy = w.sum(), (w * x).sum(), (w * y).sum(), (w * x * x).sum(), (w * x * y).sum()
    for k in range(len(df)):
        wk = w[k]
        sw, sx, sy, sxx, sxy = Sw - wk, Sx - wk * x[k], Sy - wk * y[k], Sxx - wk * x[k] ** 2, Sxy - wk * x[k] * y[k]
        if (w > 0).sum() - (wk > 0) < min_lines - 1: continue
        den = sw * sxx - sx * sx
        if den <= 1e-9: continue
        b = (sw * sxy - sx * sy) / den; a = (sy - b * sx) / sw
        out[k] = norm.cdf(a + b * x[k])
    return out


def fit_at(df, xcol, x0, pcol='price', wcol='n', pmin=0.05, pmax=0.95, min_lines=4):
    """probit-linear weighted fit over all lines; returns fitted prob at x0 (NaN if < min_lines usable lines)."""
    p = df[pcol].values.astype(float); x = df[xcol].values.astype(float); w = np.minimum(df[wcol].values.astype(float), 10.0)
    ok = (p >= pmin) & (p <= pmax) & ~np.isnan(p)
    if ok.sum() < min_lines or np.ptp(x[ok]) < 3: return np.nan
    y = norm.ppf(np.clip(p[ok], 1e-3, 1 - 1e-3)); x = x[ok]; w = w[ok]
    sw, sx, sy, sxx, sxy = w.sum(), (w * x).sum(), (w * y).sum(), (w * x * x).sum(), (w * x * y).sum()
    den = sw * sxx - sx * sx
    if den <= 1e-9: return np.nan
    b = (sw * sxy - sx * sy) / den; a = (sy - b * sx) / sw
    return float(norm.cdf(a + b * x0))
