"""Millisecond-infrastructure execution engine (sensitivity study; imports the frozen src/strat engine unchanged).

Differences vs src/strat/engine.simulate (all switchable so d=15/no-platform-delay/flags-off reproduces the walk-forward grid exactly):
  * signal time = ESPN play wallclock + d + D_market   (D_market = Polymarket `secondsDelay`, per market, from Gamma)
  * limit rounded DOWN to the market tick (0.001 / 0.01)
  * minimum order size (5 shares) and 2-dp share rounding: candidates below the minimum are not fills
  * two fill models: 'first' (first print, <=limit, <=50% of the print, within TTL) and 'sweep' (all prints <=limit within a short window, 50% of each, vwap)
"""
import sys, os
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "src", "strat")); sys.path.insert(0, os.path.join(ROOT, "src", "wf"))
import numpy as np, pandas as pd
from engine import Tape
from strategy import make_cands, DEFAULT

EXEC_CACHE = "/home/user/nbadata/exec_cache"
MIN_SHARES = 5.0


def load_market_attrs(w):
    """per-market arrays aligned to w.m: platform delay D, tick, fee_rate (NaN = no fee fields)."""
    d = pd.read_parquet(f"{EXEC_CACHE}/market_delay.parquet").set_index("market_id")
    m = w.m
    D = m.market_id.map(d.seconds_delay)
    if D.isna().any():  # fall back to the cohort (game_date) median; never happens on the current data (checked in the report)
        gd = m.game_date.astype(str)
        med = D.groupby(gd).transform("median")
        D = D.fillna(med).fillna(3)
    attrs = pd.DataFrame({"market_id": m.market_id.values, "D": D.values.astype(np.int64), "tick": m.tick_size.fillna(0.001).values.astype(float),
                          "fr_mkt": m.fee_rate.values.astype(float)}).set_index("market_id")
    return attrs


def prep_cands(w, cfg, attrs, tick_round=True):
    full = {**DEFAULT, **cfg, "market_fee": True, "pre_only": True}
    c = make_cands(w, full)
    c = c[["market_id", "side", "si", "wc", "limit", "p_side", "exact", "typ", "espn_id"]].copy()
    mid = c.market_id.values
    ids = attrs.index.values; o = np.argsort(ids)
    pos = o[np.searchsorted(ids[o], mid)]
    c["D"] = attrs.D.values[pos]
    tick = attrs.tick.values[pos]
    c["fr_mkt"] = attrs.fr_mkt.values[pos]
    if tick_round:
        c["limit"] = np.round(np.floor(c.limit.values / tick + 1e-9) * tick, 6)
    return c


def _first_valid(c, keep_cols):
    """first signal (lowest si) per (market, side)."""
    c = c.sort_values(["market_id", "side", "si"], kind="stable")
    return c.drop_duplicates(["market_id", "side"], keep="first")


def sim_first(c, tape, d, use_platform_delay=True, ttl=20, cap=50.0, size_frac=0.5, min_sh=0.0, round_sz=False):
    sig = c.wc.values.astype(np.int64) + int(d) + (c.D.values if use_platform_delay else 0)
    idx = tape.first_at_or_after(c.market_id.values, c.side.values, sig + 1)
    ok = idx >= 0
    c = c[ok].copy(); idx = idx[ok]; sig = sig[ok]
    price = tape.price[idx]; psize = tape.size[idx]; fts = tape.ts[idx]
    ok = (price <= c.limit.values) & (fts - sig <= ttl)
    c = c[ok].copy()
    c["pi"] = idx[ok]; c["price"] = price[ok]; c["psize"] = psize[ok]; c["fill_ts"] = fts[ok]; c["sig_ts"] = sig[ok]
    sh = np.minimum(cap / c.price.values, size_frac * c.psize.values)
    if round_sz: sh = np.floor(sh * 100 + 1e-9) / 100
    c["shares"] = sh
    c = c[c.shares >= max(min_sh, 1e-12)]
    c = _first_valid(c, None)
    c["av_sh"] = np.nan; c["av_px"] = np.nan
    return c


def sim_sweep(c, tape, d, use_platform_delay=True, win=2, cap=50.0, size_frac=0.5, min_sh=0.0, round_sz=False, min_px=0.0):
    """Sweep: all prints in our direction with ts in [sig+1, sig+win] (win=2 -> two seconds), price <= limit and > min_px, 50% of each, until the $cap is spent."""
    sig = c.wc.values.astype(np.int64) + int(d) + (c.D.values if use_platform_delay else 0)
    pi0 = tape.first_at_or_after(c.market_id.values, c.side.values, sig + 1)
    ok = (pi0 >= 0) & (tape.ts[np.maximum(pi0, 0)] <= sig + win)
    c = c[ok].copy(); pi0 = pi0[ok]; sig = sig[ok]
    n = len(c); N = len(tape.key)
    lim = c.limit.values; key0 = tape.key[pi0]
    cost = np.zeros(n); sh = np.zeros(n); avs = np.zeros(n); avc = np.zeros(n); first_ts = np.full(n, -1, np.int64); psz0 = np.zeros(n)
    act = np.arange(n); k = 0
    while len(act):
        jj = pi0[act] + k
        jc = np.minimum(jj, N - 1)
        v = (jj < N) & (tape.key[jc] == key0[act]) & (tape.ts[jc] <= sig[act] + win)
        act = act[v]; jc = jc[v]
        if not len(act): break
        p = tape.price[jc]; q = size_frac * tape.size[jc]
        el = (p <= lim[act]) & (p > min_px)
        # uncapped availability (for the compounding capacity)
        avs[act] += np.where(el, q, 0.0); avc[act] += np.where(el, q * p, 0.0)
        room = np.maximum(cap - cost[act], 0.0) / p
        take = np.where(el, np.minimum(q, room), 0.0)
        newf = (take > 0) & (first_ts[act] < 0)
        first_ts[act[newf]] = tape.ts[jc[newf]]; psz0[act[newf]] = tape.size[jc[newf]]
        sh[act] += take; cost[act] += take * p
        act = act[cost[act] < cap - 1e-9]
        k += 1
    if round_sz:
        sh2 = np.floor(sh * 100 + 1e-9) / 100
    else:
        sh2 = sh
    good = (sh2 >= max(min_sh, 1e-12)) & (first_ts >= 0)
    c = c[good].copy()
    c["sig_ts"] = sig[good]; c["fill_ts"] = first_ts[good]; c["shares"] = sh2[good]
    c["price"] = (cost[good] / np.maximum(sh[good], 1e-12)); c["psize"] = psz0[good]
    c["av_sh"] = avs[good]; c["av_px"] = avc[good] / np.maximum(avs[good], 1e-12)
    c["pi"] = -1
    c = _first_valid(c, None)
    return c


def finish(fl, w, world):
    """attach outcome / day / end / month; keep pre-buzzer fills only."""
    yf = w.m.set_index("market_id").yes_final
    y = fl.market_id.map(yf).values.astype(float)
    fl = fl.copy()
    fl["outcome"] = np.where(fl.side.values == 1, y, 1 - y)
    fl = fl[~np.isnan(fl.outcome)].copy()
    fl["day"] = fl.espn_id.map(w.gday).astype(str)
    fl["end"] = fl.espn_id.map(w.end)
    fl = fl[fl.fill_ts < fl.end].copy()
    fl["world"] = world
    fl["month"] = fl.day.str[:7]
    return fl.drop(columns=["wc"])


FILL_COLS = ["cfg", "world", "month", "day", "espn_id", "market_id", "side", "si", "pi", "sig_ts", "fill_ts", "end", "price", "psize", "shares", "limit", "p_side",
             "exact", "typ", "outcome", "fr_mkt", "D", "av_sh", "av_px"]


def capacity_first(fl, tape, window_s=10, size_frac=0.5):
    """vectorised copy of src/strat/compound.add_capacity (first-print fills): 50% of every print at <= limit in the same (market, side)
    within window_s seconds after the fill print (including it)."""
    pi = fl.pi.values.astype(np.int64); lim = fl.limit.values; N = len(tape.key)
    key0 = tape.key[pi]; t0 = tape.ts[pi]
    s = np.zeros(len(fl)); cs = np.zeros(len(fl)); act = np.arange(len(fl)); k = 0
    while len(act):
        jj = pi[act] + k; jc = np.minimum(jj, N - 1)
        v = (jj < N) & (tape.key[jc] == key0[act]) & (tape.ts[jc] <= t0[act] + window_s)
        act = act[v]; jc = jc[v]
        if not len(act): break
        p = tape.price[jc]; q = size_frac * tape.size[jc]; el = p <= lim[act]
        s[act] += np.where(el, q, 0.0); cs[act] += np.where(el, q * p, 0.0); k += 1
    out = fl.copy(); out["av_sh"] = s; out["av_px"] = np.where(s > 0, cs / np.maximum(s, 1e-12), np.nan)
    return out
