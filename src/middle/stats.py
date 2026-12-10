import numpy as np, pandas as pd

def summarize(pk, days, gids, cap_label="$50 cap"):
    """pk: package DataFrame; days: list of all game days; gids: list of all game ids of the split."""
    r = dict(n=len(pk), n_days=len(days), n_games=len(gids))
    if len(pk) == 0:
        r.update(pnl=0.0, sharpe=np.nan, t_game=np.nan, c_per_dollar=np.nan, pk_per_day=0.0, usd_per_day=0.0); return r
    d = pk.groupby("date").pnl.sum().reindex(days, fill_value=0.0)
    mu, sd = d.mean(), d.std(ddof=1)
    gp = pk.groupby("game").pnl.sum().reindex(gids, fill_value=0.0)
    cost = pk.cost.sum()
    top = pk.groupby("game").pnl.sum().sort_values(ascending=False).index[:10]
    h = pk[pk.n_buy > 1]
    r.update(pnl=pk.pnl.sum(), sharpe=mu / sd * np.sqrt(200) if sd > 0 else np.nan,
             t_game=gp.mean() / (gp.std(ddof=1) / np.sqrt(len(gp))) if gp.std(ddof=1) > 0 else np.nan,
             c_per_dollar=100 * pk.pnl.sum() / cost if cost > 0 else np.nan, pk_per_day=len(pk) / len(days), usd_per_day=mu,
             cost=cost, win=float((pk.pnl > 0).mean()), hedged=float(pk.hedged.mean()), one_legged=float(pk.one_legged.mean()),
             exited=float(pk.exited.mean()), leg2_filled=float((pk.n_buy > 1).mean()), netlock=float(pk.netlock.mean()),
             hit_real=float(h.hit.mean()) if len(h) else np.nan, hit_impl=float(h.impl.mean()) if len(h) else np.nan,
             lockup_h=float(((pk.settle - pk.t0) / 3600).mean()), pnl_ex_top10=pk[~pk.game.isin(top)].pnl.sum(),
             pnl_leg2=float(h.pnl.sum()) if len(h) else 0.0, pnl_one=float(pk[pk.n_buy == 1].pnl.sum()), worst=pk.pnl.min())
    return r
