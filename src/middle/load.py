"""Loader: total/spread/moneyline prints for a date range -> compact per-world frames (cached under /home/user/nbadata/middle_cache, not in repo)."""
import os, glob, numpy as np, pandas as pd
POLY = "/home/user/nbadata/poly"; CACHE = "/home/user/nbadata/middle_cache"
TYPES = ["total", "spread", "moneyline"]

def markets(d0, d1):
    m = pd.read_parquet(f"{POLY}/markets.parquet")
    m = m[m.market_type.isin(TYPES) & (m.n_fills > 0) & m.yes_final.notna() & m.game_start_ts.notna()]
    m = m[(m.game_date.astype(str) >= d0) & (m.game_date.astype(str) <= d1)].copy()
    m["game_date"] = m.game_date.astype(str)
    m["fee_rate"] = m.fee_rate.fillna(0.0)
    # spread: YES team is team that must win by > |line|; line parsed negative for favourite.  normalise: yes_is_home
    m["yes_home"] = (m.yes_team == m.home)
    return m.reset_index(drop=True)

def fills(mk):
    ids = set(mk.market_id.astype(int)); months = sorted({d[:7] for d in mk.game_date.unique()})
    # fills of a game may be in the month before the game_date (pre-game) or after; load months-1..+1
    allm = sorted(os.listdir(f"{POLY}/fills")); want = []
    for ym in allm:
        y = ym.split("=")[1]
        want.append(ym)
    out = []
    mid = mk.market_id.values.astype(np.int64)
    # restrict to month window to save time
    lo = pd.Timestamp(min(mk.game_date)) - pd.Timedelta(days=10); hi = pd.Timestamp(max(mk.game_date)) + pd.Timedelta(days=3)
    for ym in allm:
        y = ym.split("=")[1]; t0 = pd.Timestamp(y + "-01"); t1 = t0 + pd.offsets.MonthEnd(1) + pd.Timedelta(days=1)
        if t1 < lo or t0 > hi: continue
        f = pd.read_parquet(f"{POLY}/fills/{ym}", columns=["ts", "market_id", "yes_price", "size", "tby", "maker_id", "taker_id"])
        f = f[f.market_id.isin(ids) & (f.maker_id != f.taker_id)]
        out.append(f[["ts", "market_id", "yes_price", "size", "tby"]])
    f = pd.concat(out, ignore_index=True)
    f["market_id"] = f.market_id.astype(np.int32)
    gs = mk.set_index("market_id").game_start_ts
    g = f.market_id.map(gs).values
    keep = ~np.isnan(g) & (f.ts.values >= g - 600) & (f.ts.values <= g + 5 * 3600)   # in-game window (+10 min pre-game reference)
    f = f[keep].copy()
    return f.sort_values(["market_id", "ts"], kind="stable").reset_index(drop=True)

def world(name, d0, d1):
    p = f"{CACHE}/{name}"
    if os.path.exists(p + "_f.parquet"):
        return pd.read_parquet(p + "_m.parquet"), pd.read_parquet(p + "_f.parquet")
    mk = markets(d0, d1); f = fills(mk)
    mk.to_parquet(p + "_m.parquet"); f.to_parquet(p + "_f.parquet")
    return mk, f
