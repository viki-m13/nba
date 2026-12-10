"""Calibration helpers: Wilson CI, reliability tables (game-clustered), comeback table."""
import numpy as np, pandas as pd

BIN_EDGES = [0.0, 0.5, 0.90, 0.95, 0.97, 0.98, 0.99, 0.995, 0.999, 1.0000001]
TAIL_EDGES = [0.90, 0.95, 0.97, 0.98, 0.99, 0.995, 0.999, 1.0000001]
T_EDGES = [0, 30, 60, 120, 300, 720, 1440, 2881]


def wilson(k, n, z=1.96):
    k = np.asarray(k, float); n = np.asarray(n, float)
    with np.errstate(invalid="ignore", divide="ignore"):
        ph = k / n; den = 1 + z * z / n
        c = (ph + z * z / (2 * n)) / den
        h = z * np.sqrt(ph * (1 - ph) / n + z * z / (4 * n * n)) / den
    return c - h, c + h


def tail_table(df, pcol="p", ycol="y", tcol="t", gcol="espn_id", edges=TAIL_EDGES, tedges=T_EDGES, by_bucket=True):
    """Favorite-side reliability.  pf = max(p,1-p); win = favored side won.
    n_events counts all play-states; n_games uses ONE state per (game, cell): the first state to enter the cell
    (a stopping time, so calibration is unbiased) -> honest, independent counts and Wilson CIs."""
    d = df[[gcol, pcol, ycol, tcol]].copy()
    d["pf"] = np.maximum(d[pcol], 1 - d[pcol]); d["w"] = np.where(d[pcol] >= 0.5, d[ycol], 1 - d[ycol])
    d = d[d.pf >= edges[0]]
    d["bin"] = pd.cut(d.pf, edges, right=False, labels=[f"[{edges[i]:.3f},{min(edges[i+1],1):.3f})" for i in range(len(edges) - 1)])
    d["tb"] = pd.cut(d[tcol], tedges, right=False, labels=[f"{tedges[i]}-{tedges[i+1]}s" for i in range(len(tedges) - 1)]) if by_bucket else "all"
    rows = []
    for (b, tb), x in d.groupby(["bin", "tb"], observed=True):
        f = x.groupby(gcol, sort=False).head(1)  # rows are time-ordered within game
        n = len(f); k = int(f.w.sum()); lo, hi = wilson(k, n)
        rows.append(dict(bin=b, secs_left=tb, n_events=len(x), n_games=n, mean_pred=f.pf.mean(), obs_rate=k / n,
                         ci_lo=float(lo), ci_hi=float(hi), losses=n - k,
                         exp_losses=float((1 - f.pf).sum()), covered=bool(lo <= f.pf.mean() <= hi)))
    return pd.DataFrame(rows)


def comeback_table(states, Xs=range(5, 21), Ts=(30, 60, 120, 180, 300, 600), gcol="espn_id"):
    """For each game, using the FIRST state (in time) where the leader has lead >= X and secs_left (regulation) <= T:
    did the leader lose?  Reported on independent games.  Regulation states only (period<=4); 'lost' includes losing
    in overtime after the lead was blown."""
    s = states
    absm = s.margin.abs(); lead_home = s.margin > 0
    res = []
    for X in Xs:
        for T in Ts:
            m = (absm >= X) & (s.t <= T) & (s.period <= 4)
            f = s[m].groupby(gcol, sort=False).head(1)
            lead_won = np.where(f.margin > 0, f.y == 1, f.y == 0)
            n = len(f); k = int((~lead_won).sum())
            lo, hi = wilson(n - k, n) if n else (np.nan, np.nan)
            res.append(dict(lead_ge=X, secs_left_le=T, n_games=n, n_lost=k, loss_rate=k / n if n else np.nan,
                            loss_ci_lo=1 - hi if n else np.nan, loss_ci_hi=1 - lo if n else np.nan))
    return pd.DataFrame(res)
