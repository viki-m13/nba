"""Remaining-points (totals), final-margin (spreads) and OT models.  Pure, vectorized, deterministic.

    p_total_over(cur_total, secs_left, margin, line, period=1, pre_total=None, p0=0.5, rec_pts=None, rec_secs=None,
                 poss=None, ft_owed=None, home_pf=None, away_pf=None, elapsed=None)  -> P(final total > line)
    p_margin_over(cur_total, secs_left, margin, spread, ...same...)                  -> P(final home margin > spread)
    total_quantiles / margin_quantiles(..., q)                                         -> quantiles of final total / margin
    p_ot(margin, secs_left, ...)                                                       -> P(game goes to OT) (regulation states)

secs_left: seconds left in regulation if period<=4, else seconds left in the current OT period.
Final total/margin INCLUDE any overtime.  Lines: P(T > L) = P(T >= floor(L)+1) for integer-valued T, so integer lines
treat a push as "not over" (use p_total_ge for >=).
Mean/scale are gradient-boosted regressors; the shape of the standardized residual distribution is empirical, by
seconds-left bucket, from OUT-OF-FOLD residuals on seasons <= 2024-25 only (see fit_tm.py).
"""
import os, pickle
import numpy as np
from scipy.special import ndtri

_D = os.path.join(os.path.dirname(os.path.abspath(__file__)), "params")
_M = None
FEATS = ["t", "ot", "elapsed", "cur_total", "margin", "absm", "pre_total", "p0", "ppm_obs", "rec_ppm", "poss", "pend",
         "ft_owed", "home_pf", "away_pf"]
LEAGUE_PRE_TOTAL = 226.0


def load(path=os.path.join(_D, "tm_models.pkl")):
    global _M
    with open(path, "rb") as f:
        _M = pickle.load(f)
    return _M


def _featmat(cur_total, secs_left, margin, period, pre_total, p0, rec_pts, rec_secs, poss, ft_owed, home_pf, away_pf, pend, elapsed):
    cur_total, secs_left, margin, period = np.broadcast_arrays(*(np.atleast_1d(np.asarray(a, float)) for a in (cur_total, secs_left, margin, period)))
    shp = cur_total.shape
    def b(a, d):
        return np.full(shp, d, float).ravel() if a is None else np.broadcast_to(np.atleast_1d(np.asarray(a, float)), shp).ravel()
    ct = cur_total.ravel(); t = np.clip(secs_left.ravel(), 0, 2880.0); m = margin.ravel(); per = period.ravel()
    ot = (per > 4).astype(float)
    if elapsed is None:
        el = np.where(ot > 0, 2880.0 + (per - 5) * 300.0 + (300.0 - t), 2880.0 - t)
    else:
        el = b(elapsed, 0.0)
    pre = b(pre_total, LEAGUE_PRE_TOTAL); p0v = b(p0, 0.5)
    ppm = ct / (el + 1.0)
    if rec_pts is None or rec_secs is None:
        rs = np.minimum(el, 360.0); rp = ct * rs / (el + 1.0)
    else:
        rs = b(rec_secs, 360.0); rp = b(rec_pts, 0.0)
    X = np.stack([t, ot, el, ct, m, np.abs(m), pre, p0v, ppm, rp / (rs + 1.0), b(poss, 0.0), b(pend, 0.0), b(ft_owed, 0.0),
                  np.minimum(b(home_pf, 2.0), 10), np.minimum(b(away_pf, 2.0), 10)], 1)
    return X, shp, ct, m, t, ot


def _regime(kind, margin):
    """closeness regime (|margin| buckets; for 'margin' also the sign: shape of the final-margin residual differs
    between leader/trailer)."""
    r = np.digitize(np.abs(margin), [5, 10, 18])
    return r + (4 if kind == "margin" else 0) * (margin < 0)


def _interp_quant(Q, t, ot, kind, margin):
    """Per-row standardized-residual quantile vector, interpolating between seconds-left bucket centers in log(t+1)."""
    out = np.empty((len(t), len(Q["probs"])))
    reg = _regime(kind, margin)
    for flag in (0, 1):
        for r in list(np.unique(reg[ot == flag])):
            sel = (ot == flag) & (reg == r)
            tab = Q[kind][flag].get(int(r)) or Q[kind][flag]["all"]
            cen = np.log(np.asarray(tab["centers"]) + 1.0); V = np.asarray(tab["q"])
            x = np.log(t[sel] + 1.0)
            if len(cen) == 1:
                out[sel] = V[0]; continue
            j = np.clip(np.searchsorted(cen, x) - 1, 0, len(cen) - 2)
            w = np.clip((x - cen[j]) / (cen[j + 1] - cen[j]), 0, 1)[:, None]
            out[sel] = (1 - w) * V[j] + w * V[j + 1]
    return out


def _cdf(qv, probs, u):
    n = len(u); P = np.asarray(probs)
    idx = (qv < u[:, None]).sum(1)  # number of quantiles below u
    idx = np.clip(idx, 1, len(P) - 1)
    r = np.arange(n)
    q0, q1 = qv[r, idx - 1], qv[r, idx]
    w = np.clip((u - q0) / np.maximum(q1 - q0, 1e-9), 0, 1)
    p = P[idx - 1] * (1 - w) + P[idx] * w
    # tails: exponential decay beyond outermost quantiles
    lo = u < qv[:, 0]; hi = u > qv[:, -1]
    if lo.any():
        sc = np.maximum(qv[lo, 1] - qv[lo, 0], 1e-3) / np.log(P[1] / P[0])
        p[lo] = P[0] * np.exp((u[lo] - qv[lo, 0]) / sc)
    if hi.any():
        sc = np.maximum(qv[hi, -1] - qv[hi, -2], 1e-3) / np.log((1 - P[-2]) / (1 - P[-1]))
        p[hi] = 1 - (1 - P[-1]) * np.exp(-(u[hi] - qv[hi, -1]) / sc)
    return np.clip(p, 1e-6, 1 - 1e-6)


def _dist(kind, M, args):
    X, shp, ct, m, t, ot = _featmat(*args)
    mu = M[kind]["mean"].predict(X); sg = np.maximum(M[kind]["scale"].predict(X), 0.3)
    qv = _interp_quant(M["quant"], t, ot, kind, m)
    return mu, sg, qv, shp, ct, m


def _args(cur_total, secs_left, margin, period, pre_total, p0, rec_pts, rec_secs, poss, ft_owed, home_pf, away_pf, poss_pending, elapsed):
    return (cur_total, secs_left, margin, period, pre_total, p0, rec_pts, rec_secs, poss, ft_owed, home_pf, away_pf, poss_pending, elapsed)


def _sc(f):
    import functools
    @functools.wraps(f)
    def w(*a, **k):
        names = f.__code__.co_varnames[:f.__code__.co_argcount]
        vals = list(a) + [k[n] for n in names[len(a):] if n in k]
        main = [v for n, v in zip(names, list(a) + [k.get(n) for n in names[len(a):]]) if n in ("cur_total", "secs_left", "margin", "line", "spread", "q", "period")]
        scalar = all(np.ndim(v) == 0 for v in main if v is not None)
        r = f(*a, **k)
        return float(np.ravel(r)[0]) if scalar else r
    return w


@_sc
def p_total_over(cur_total, secs_left, margin, line, period=1, pre_total=None, p0=0.5, rec_pts=None, rec_secs=None,
                 poss=None, ft_owed=None, home_pf=None, away_pf=None, poss_pending=None, elapsed=None, models=None):
    M = models or _M or load()
    cur_total, secs_left, margin, period, line = np.broadcast_arrays(*(np.atleast_1d(np.asarray(x, float)) for x in (cur_total, secs_left, margin, period, line)))
    a = _args(cur_total, secs_left, margin, period, pre_total, p0, rec_pts, rec_secs, poss, ft_owed, home_pf, away_pf, poss_pending, elapsed)
    mu, sg, qv, shp, ct, m = _dist("total", M, a)
    L = line.ravel()
    thr = np.floor(L) + 0.5 - ct          # T > L  <=>  R >= floor(L)+1 - ct  <=>  R > floor(L)+0.5-ct
    u = (thr - mu) / sg
    out = 1 - _cdf(qv, M["quant"]["probs"], u)
    done = (secs_left.ravel() <= 0) & (m != 0)   # clock at 0 with a decided game: final total == cur_total
    out = np.where(done, (ct > L).astype(float), out)
    return out.reshape(shp)


def p_total_ge(cur_total, secs_left, margin, line, **kw):
    return p_total_over(cur_total, secs_left, margin, np.asarray(line, float) - 1.0, **kw)


@_sc
def p_margin_over(cur_total, secs_left, margin, spread, period=1, pre_total=None, p0=0.5, rec_pts=None, rec_secs=None,
                  poss=None, ft_owed=None, home_pf=None, away_pf=None, poss_pending=None, elapsed=None, models=None):
    """P(final home margin > spread).  Final margin includes OT.  Home 'covers -s.5' <=> margin > s."""
    M = models or _M or load()
    cur_total, secs_left, margin, period, spread = np.broadcast_arrays(*(np.atleast_1d(np.asarray(x, float)) for x in (cur_total, secs_left, margin, period, spread)))
    a = _args(cur_total, secs_left, margin, period, pre_total, p0, rec_pts, rec_secs, poss, ft_owed, home_pf, away_pf, poss_pending, elapsed)
    mu, sg, qv, shp, ct, m = _dist("margin", M, a)
    S = spread.ravel()
    thr = np.floor(S) + 0.5 - m
    u = (thr - mu) / sg
    out = 1 - _cdf(qv, M["quant"]["probs"], u)
    done = (secs_left.ravel() <= 0) & (m != 0)
    out = np.where(done, (m > S).astype(float), out)
    return out.reshape(shp)


def _quantile(kind, base, q, a, models):
    M = models or _M or load()
    mu, sg, qv, shp, ct, m = _dist(kind, M, a)
    P = np.asarray(M["quant"]["probs"])
    uq = np.array([np.interp(q, P, row) for row in qv]) if np.ndim(q) == 0 else None
    return (mu + sg * uq + (ct if kind == "total" else m)).reshape(shp)


def total_quantile(cur_total, secs_left, margin, q, period=1, **kw):
    a = _args(cur_total, secs_left, margin, period, kw.get("pre_total"), kw.get("p0", 0.5), kw.get("rec_pts"), kw.get("rec_secs"),
              kw.get("poss"), kw.get("ft_owed"), kw.get("home_pf"), kw.get("away_pf"), kw.get("poss_pending"), kw.get("elapsed"))
    return _quantile("total", 0, q, a, kw.get("models"))


def margin_quantile(cur_total, secs_left, margin, q, period=1, **kw):
    a = _args(cur_total, secs_left, margin, period, kw.get("pre_total"), kw.get("p0", 0.5), kw.get("rec_pts"), kw.get("rec_secs"),
              kw.get("poss"), kw.get("ft_owed"), kw.get("home_pf"), kw.get("away_pf"), kw.get("poss_pending"), kw.get("elapsed"))
    return _quantile("margin", 0, q, a, kw.get("models"))


@_sc
def p_ot(margin, secs_left, cur_total=110.0, period=4, pre_total=None, p0=0.5, models=None, **kw):
    """P(game reaches overtime | regulation state).  Only meaningful for period<=4."""
    M = models or _M or load()
    X, shp, ct, m, t, ot = _featmat(cur_total, secs_left, margin, period, pre_total, p0, kw.get("rec_pts"), kw.get("rec_secs"),
                                    kw.get("poss"), kw.get("ft_owed"), kw.get("home_pf"), kw.get("away_pf"), kw.get("poss_pending"), kw.get("elapsed"))
    return M["ot"].predict_proba(X)[:, 1].reshape(shp)
