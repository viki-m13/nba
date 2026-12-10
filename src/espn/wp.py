"""In-game NBA win probability (home team).  Pure, vectorized, deterministic.

    win_prob(margin, secs_left, period, p0=0.5, poss=None, ft_owed=None, poss_pending=None) -> P(home wins)

margin        home score - away score (points)
secs_left     seconds left in REGULATION if period <= 4 (e.g. 2880 at tip); seconds left in the current OT
              period if period >= 5 (0..300).
period        1..4 regulation, 5+ overtime.
p0            pregame home win probability (e.g. from Polymarket's own pregame price, or Elo p0 in this repo).
poss          +1 home has/gets the ball, -1 away, 0/None unknown.
ft_owed       signed free throws still owed (+n = home shoots n more, -n = away shoots n more), default 0.
poss_pending  True if possession is only tentative (after a missed shot/FT, before the rebound).

Structure: Stern/Brownian base statistic z0 = (margin + m0*t/2880) / (SIG*sqrt(t+TAU)), m0 = 13*Phi^-1(p0),
followed by a logistic layer whose coefficients vary smoothly with log(t+3) (cubic B-splines):
logit P = sum_j B_j(log(t+tshift)) * [a_j + b_j z + c_j z|z|/6 + d_j poss + e_j ft_owed + f_j poss*pending].
Parameters in params/wp_params.json were fit ONLY on seasons <= 2024-25.
"""
import json, os
import numpy as np
from scipy.interpolate import BSpline
from scipy.special import ndtri, expit

_P = None
_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "params", "wp_params.json")


def load_params(path=_PATH):
    global _P
    with open(path) as f:
        d = json.load(f)
    d["coef"] = np.asarray(d["coef"], float); d["knots"] = np.asarray(d["knots"], float)
    _P = d
    return d


def _basis(t, knots, deg, shift=3.0):
    x = np.clip(np.log(t + shift), knots[0], knots[-1] - 1e-9)
    kn = np.r_[[knots[0]] * deg, knots, [knots[-1]] * deg]
    return BSpline.design_matrix(x, kn, deg).toarray()


def _z0(margin, t, p0, sig, tau, s0):
    m0 = ndtri(np.clip(p0, 0.01, 0.99)) * s0
    return (margin + m0 * t / 2880.0) / (sig * np.sqrt(t + tau))


def design(margin, t, p0, poss, ft_owed, pend, P):
    z = np.clip(_z0(margin, t, p0, P["sig"], P["tau"], P["s0"]), -12, 12)
    B = _basis(t, P["knots"], P["deg"], P.get("tshift", 3.0))
    cols = np.stack([np.ones_like(z), z, z * np.abs(z) / 6.0, poss, ft_owed, poss * pend], 1)
    return (B[:, :, None] * cols[:, None, :]).reshape(len(z), -1)


def win_prob(margin, secs_left, period, p0=0.5, poss=None, ft_owed=None, poss_pending=None, params=None):
    P = params or _P or load_params()
    scalar = all(np.ndim(a) == 0 for a in (margin, secs_left, period, p0, poss, ft_owed, poss_pending))
    margin, secs_left, period, p0 = np.broadcast_arrays(*(np.atleast_1d(np.asarray(a, float)) for a in (margin, secs_left, period, p0)))
    shp = margin.shape
    def opt(a):
        return np.zeros(shp) if a is None else np.broadcast_to(np.atleast_1d(np.asarray(a, float)), shp).ravel()
    poss, ft_owed, pend = opt(poss), opt(ft_owed), opt(poss_pending)
    t = np.clip(secs_left.ravel(), 0, 2880.0)
    X = design(margin.ravel(), t, p0.ravel(), poss, ft_owed, pend, P)
    # OT: tied/short-horizon states use the same curve (secs_left already OT-local); no extra shift needed
    out = expit(X @ P["coef"])
    # game decided when the clock is at 0 and the margin is non-zero (regulation end or OT end)
    over = secs_left.ravel() <= 0
    mg = margin.ravel()
    out = np.where(over & (mg > 0), 1.0, np.where(over & (mg < 0), 0.0, out))
    out = out.reshape(shp)
    return float(out[0]) if scalar else out
