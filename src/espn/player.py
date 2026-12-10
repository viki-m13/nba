"""Player remaining-stat model (points / rebounds / assists).  Pure, vectorized, deterministic.

    p_player_ge(stat, cur, k, mins_played, secs_left, margin, ...)   -> P(final stat >= k)
    p_player_over(stat, cur, line, ...)                              -> P(final stat > line)  (= P(>= floor(line)+1))
    player_mean_remaining(stat, cur, ...)                            -> E[remaining stat]

stat in {"pts","reb","ast"}.  cur = player's current count; mins_played = minutes on court so far (from substitution
tracking); secs_left = regulation seconds left (OT approximated by OT-local secs_left, not separately fit);
margin = the player's own team lead (points).  Optional pregame inputs: rate_pm (stat per minute prior), exp_min
(expected minutes), pstart (prior start prob.), ngames; others = (cur of the two other stats in pts,reb,ast order,
excluding `stat`).  Remaining stat ~ NegBin(mean = HGB-Poisson prediction, dispersion by mean-bucket), then a per-seconds-left
isotonic calibration of P(final>=k) fit on held-out 2023-24/2024-25 (mean model trained on 2019-20..2022-23 only).
Fit only on seasons <= 2024-25 (see fit_player.py).
"""
import os, pickle
import numpy as np
from scipy.stats import nbinom

_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "params", "player_models.pkl")
_M = None
STATS = ["pts", "reb", "ast"]
R0 = {"pts": 0.46, "reb": 0.18, "ast": 0.11}


def load(path=_PATH):
    global _M
    with open(path, "rb") as f: _M = pickle.load(f)
    return _M


def _X(stat, cur, mins_played, secs_left, margin, rate_pm, exp_min, on_court, starter, pstart, ngames, others, p0_team, pre_total):
    cur, mins, sl, mg = np.broadcast_arrays(*(np.atleast_1d(np.asarray(a, float)) for a in (cur, mins_played, secs_left, margin)))
    shp = cur.shape
    def b(a, d):
        return np.full(shp, d, float).ravel() if a is None else np.broadcast_to(np.atleast_1d(np.asarray(a, float)), shp).ravel()
    cur = cur.ravel(); mins = mins.ravel(); sl = np.clip(sl.ravel(), 0, 2880.0); mg = mg.ravel()
    st = b(starter, 0.0)
    rate = b(rate_pm, R0[stat]); em = b(exp_min, None) if exp_min is not None else np.where(st > 0, 30.0, 16.0)
    ps = b(pstart, None) if pstart is not None else np.where(st > 0, 0.9, 0.2)
    if others is None:
        o1 = mins * R0[[s for s in STATS if s != stat][0]]; o2 = mins * R0[[s for s in STATS if s != stat][1]]
    else:
        o1 = np.broadcast_to(np.asarray(others[0], float), shp).ravel(); o2 = np.broadcast_to(np.asarray(others[1], float), shp).ravel()
    X = np.stack([cur, mins, sl, b(on_court, 1.0), st, mg, np.abs(mg), rate, em, ps, np.minimum(b(ngames, 30.0), 100), cur / (mins + 1.0),
                  b(p0_team, 0.5), b(pre_total, 226.0), o1, o2], 1).astype(np.float32)
    return X, shp, cur


def _alpha(M, stat, mu):
    return np.interp(mu, M[stat]["alpha_centers"], M[stat]["alphas"])


def _mu(stat, models, args):
    M = models or _M or load()
    X, shp, cur = _X(stat, *args)
    mu = np.maximum(M[stat]["model"].predict(X), 1e-3)
    return M, mu, shp, cur


def player_mean_remaining(stat, cur, mins_played, secs_left, margin, models=None, **kw):
    args = _args(cur, mins_played, secs_left, margin, kw)
    M, mu, shp, _ = _mu(stat, models, args)
    return mu.reshape(shp)


def _args(cur, mins_played, secs_left, margin, kw):
    return (cur, mins_played, secs_left, margin, kw.get("rate_pm"), kw.get("exp_min"), kw.get("on_court", 1.0), kw.get("starter", 0.0),
            kw.get("pstart"), kw.get("ngames", 30), kw.get("others"), kw.get("p0_team", 0.5), kw.get("pre_total"))


def p_player_ge(stat, cur, k, mins_played, secs_left, margin, models=None, **kw):
    scalar = all(np.ndim(a) == 0 for a in (cur, k, mins_played, secs_left, margin))
    cur_a = np.asarray(cur, float); k_a = np.asarray(k, float)
    cur_b, k_b = np.broadcast_arrays(*(np.atleast_1d(a) for a in (cur_a, k_a)))
    args = _args(cur_b, mins_played, secs_left, margin, kw)
    M, mu, shp, curv = _mu(stat, models, args)
    kk = np.broadcast_to(k_b, shp).ravel()
    need = kk - curv                        # need >= need more
    al = _alpha(M, stat, mu); n = 1.0 / al; p = n / (n + mu)
    sf = 1.0 - nbinom.cdf(np.maximum(need, 1) - 1, n, p)
    cal = M[stat].get("calib")
    if cal is not None and kw.get("calibrate", True):
        sl = np.clip(np.broadcast_to(np.atleast_1d(np.asarray(secs_left, float)), shp).ravel(), 0, 2880)
        bi = np.digitize(sl, M[stat]["calib_edges"][1:-1])
        for j, (cx, cy) in enumerate(cal):
            s = bi == j
            if s.any(): sf[s] = np.interp(sf[s], cx, cy)
    sf = np.where(need <= 0, 1.0, sf).reshape(shp)
    return float(sf.ravel()[0]) if scalar else sf


def p_player_over(stat, cur, line, mins_played, secs_left, margin, models=None, **kw):
    return p_player_ge(stat, cur, np.floor(np.asarray(line, float)) + 1.0, mins_played, secs_left, margin, models=models, **kw)
