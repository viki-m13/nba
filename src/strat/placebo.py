"""Placebos: (a) random side on the same signals, (b) buy-any-favourite-at-market (no model) at the same signal times."""
import numpy as np, pandas as pd
from engine import *
from strategy import *


def placebo_random_side(w, cfg, cands, reps=40, seed=0):
    cfg = {**DEFAULT, **cfg}
    rng = np.random.default_rng(seed); res = []
    for r in range(reps):
        c = cands.copy()
        flip = rng.random(len(c)) < 0.5
        c["side"] = np.where(flip, 1 - c.side.values, c.side.values)
        fl = simulate(c, w.tape, None, d=cfg["d"], cap=cfg["cap"], ttl=cfg["ttl"], max_fills=cfg["max_fills"], slip=cfg["slip"])
        fl["end"] = fl.espn_id.map(w.end); fl = fl[fl.fill_ts < fl.end]
        fl = settle(fl, w.m, fee_rate=cfg["fee"])
        if len(fl): res.append(dict(n=len(fl), pnl=fl.pnl.sum(), c_per_share=100 * fl.pnl.sum() / fl.shares.sum()))
    return pd.DataFrame(res)


def last_price(w, c, lookback=300):
    """last printed yes_price (any side) at or before signal ts for each (market, sig_ts); NaN if none within lookback."""
    f = w.f[["market_id", "ts", "yes_price"]].astype({"ts": "int64"}).sort_values("ts")
    q = c[["market_id", "sig_ts"]].astype({"sig_ts": "int64"}).copy(); q["i"] = np.arange(len(q)); q = q.sort_values("sig_ts")
    x = pd.merge_asof(q, f.rename(columns={"ts": "pts"}), left_on="sig_ts", right_on="pts", by="market_id", direction="backward", tolerance=lookback)
    x = x.sort_values("i")
    return x.yes_price.values


def placebo_favourite(w, cfg, cands, p_floor=None):
    cfg = {**DEFAULT, **cfg}
    c = cands.drop_duplicates(["market_id", "si"]).copy()
    c["sig_ts"] = c.wc.values.astype(np.int64) + cfg["d"]
    lp = last_price(w, c)
    c["lp"] = lp; c = c[~np.isnan(c.lp)]
    pf = cfg["p_min"] if p_floor is None else p_floor
    c["side"] = np.where(c.lp >= 0.5, 1, 0); c["fav_px"] = np.where(c.lp >= 0.5, c.lp, 1 - c.lp)
    c = c[c.fav_px >= pf]
    c["limit"] = 0.999
    fl = simulate(c, w.tape, None, d=cfg["d"], cap=cfg["cap"], ttl=cfg["ttl"], max_fills=cfg["max_fills"], slip=cfg["slip"])
    fl["end"] = fl.espn_id.map(w.end); fl = fl[fl.fill_ts < fl.end]
    fl = settle(fl, w.m, fee_rate=cfg["fee"])
    fl["day"] = fl.espn_id.map(w.gday)
    return fl
