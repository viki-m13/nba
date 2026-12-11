#!/usr/bin/env python3
"""Stage 1: simulate the 8-config grid x 5 delays (+ placebo inputs) on the totals world.  Writes /home/user/nbadata/totals/sims/*.parquet
Engine = src/exec/xengine.sim_first (first-print taker fill) with the SPEC rules (platform delay, tick floor, >=5 shares, 2-dp shares, prints <= $0.02 excluded, pre-buzzer only)."""
import sys, os, itertools, json
for p in ("src/exec", "src/strat", "src/wf", "src/espn"): sys.path.insert(0, "/home/user/nba/" + p)
import numpy as np, pandas as pd
import xengine as X
from engine import Tape
from strategy import World, make_cands, DEFAULT
T = "/home/user/nbadata/totals"; OUT = f"{T}/sims"; os.makedirs(OUT, exist_ok=True)
TYPES = ("total", "1h_total")
DELAYS = [22, 30, 35, 15, 5]
GRID = {f"T_p{p}_e{e}_s{n}": dict(p_min=p, edge=e, N=n) for p, e, n in itertools.product((0.97, 0.99), (0.01, 0.02), (0, 10))}
MIN_PX = 0.02


def load_world():
    m = pd.read_parquet(f"{T}/markets.parquet"); S = pd.read_parquet(f"{T}/states.parquet"); f = pd.read_parquet(f"{T}/fills.parquet"); P = pd.read_parquet(f"{T}/panel.parquet")
    m = m[m.market_id.isin(P.market_id.unique())].reset_index(drop=True)
    f = f[f.market_id.isin(m.market_id)]
    # SPEC: prints whose price on the side the taker bought is <= $0.02 are excluded from the tape
    px_side = np.where(f.tby.values, f.yes_price.values, 1.0 - f.yes_price.values)
    f = f[px_side > MIN_PX]
    w = World(m, S, f, P)
    return w


def attrs(w):
    m = w.m
    return pd.DataFrame({"market_id": m.market_id.values, "D": m.seconds_delay.fillna(0).astype(int).values, "tick": m.tick_size.fillna(0.001).values.astype(float),
                         "fr_mkt": m.fee_rate.values.astype(float)}).set_index("market_id")


def base_cands(w, A):
    """all candidates at p_min=0.97 with the stability flags; limits are (re)computed per config."""
    cfg = {**DEFAULT, "types": TYPES, "p_min": 0.97, "p_max": 1.0, "edge": 0.0, "pre_only": True}
    c = make_cands(w, cfg)
    c = c[["market_id", "side", "si", "wc", "p_side", "exact", "typ", "espn_id"]].copy()
    # next wallclock at which the total score changes after state si (same game); stable_N = no change within N wallclock seconds after wc
    S = w.S; ct = S.cur_total.values; wc = S.wc.values.astype(np.int64); eid = S.espn_id.values
    nxt = np.full(len(S), np.iinfo(np.int64).max, np.int64)
    for _, idx in S.groupby("espn_id", sort=False).indices.items():
        c_ = ct[idx]; w_ = wc[idx]; n = len(idx)
        chg = np.r_[c_[1:] != c_[:-1], False]              # play k -> k+1 changes score
        # next change wallclock: for each k, wallclock of the first later play whose score differs from play k's score
        nc = np.full(n, np.iinfo(np.int64).max, np.int64); last = np.iinfo(np.int64).max
        for k in range(n - 2, -1, -1):
            if chg[k]: last = w_[k + 1]
            nc[k] = last
        nxt[idx] = nc
    c["nxt_chg"] = nxt[c.si.values]
    mid = c.market_id.values; ids = A.index.values; o = np.argsort(ids); pos = o[np.searchsorted(ids[o], mid)]
    c["D"] = A.D.values[pos]; c["tick"] = A.tick.values[pos]; c["fr_mkt"] = A.fr_mkt.values[pos]
    return c


def cfg_cands(c, p_min, edge, N):
    x = c[c.p_side >= p_min - 1e-12]
    if N > 0: x = x[x.nxt_chg > x.wc + N]
    x = x.copy()
    lim = np.minimum(x.p_side.values - edge, 1.0)
    x["limit"] = np.round(np.floor(lim / x.tick.values + 1e-9) * x.tick.values, 6)
    return x


def run(w, c, name, cf, d, shift=0, keep_cols=None):
    x = cfg_cands(c, cf["p_min"], cf["edge"], cf["N"])
    x = x.assign(wc=x.wc + cf["N"] + shift)       # guard N waits N seconds; shift = placebo
    fl = X.sim_first(x, w.tape, d=d, use_platform_delay=True, ttl=20, cap=50.0, size_frac=0.5, min_sh=X.MIN_SHARES, round_sz=True)
    fl = X.finish(fl.assign(cfg=name), w, "T")
    fl = X.capacity_first(fl, w.tape)
    return fl


if __name__ == "__main__":
    w = load_world(); A = attrs(w)
    print("world", len(w.m), "markets", w.m.espn_event_id.nunique(), "games", len(w.f), "fills", flush=True)
    c = base_cands(w, A)
    print("base cands", len(c), flush=True)
    c.to_parquet(f"{OUT}/base_cands.parquet")
    for d in DELAYS:
        parts = [run(w, c, name, cf, d) for name, cf in GRID.items()]
        F = pd.concat(parts, ignore_index=True); F["d"] = d
        F.to_parquet(f"{OUT}/grid_d{d}.parquet")
        print("d", d, len(F), flush=True)
    json.dump(dict(days=sorted(map(str, w.days))), open(f"{OUT}/days.json", "w"))
    print("DONE")
