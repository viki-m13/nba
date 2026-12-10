"""Honest-taker fill engine + P&L + statistics.  All arrays are numpy; vectorized composite-key searchsorted."""
import numpy as np, pandas as pd

BIG = np.int64(1) << 32


class Tape:
    """Prints per (market, side).  side 1 = buy YES (taker bought YES-equivalent, price=yes_price);
    side 0 = buy NO (taker sold YES-equivalent, price = 1 - yes_price).  Wash rows (maker==taker) removed."""
    def __init__(self, fills):
        f = fills[fills.maker_id != fills.taker_id]
        side = f.tby.values.astype(np.int64)
        key = f.market_id.values.astype(np.int64) * 2 + side
        price = np.where(f.tby.values, f.yes_price.values, 1.0 - f.yes_price.values)
        ck = key * BIG + f.ts.values.astype(np.int64)
        o = np.argsort(ck, kind="stable")
        self.ck = ck[o]; self.price = price[o]; self.size = f["size"].values[o]; self.ts = f.ts.values.astype(np.int64)[o]
        self.key = key[o]

    def first_at_or_after(self, market_id, side, sig_ts):
        k = market_id.astype(np.int64) * 2 + side.astype(np.int64)
        idx = np.searchsorted(self.ck, k * BIG + sig_ts.astype(np.int64), side="left")
        ok = idx < len(self.ck)
        idc = np.minimum(idx, len(self.ck) - 1)
        ok &= self.key[idc] == k
        return np.where(ok, idc, -1)


def simulate(cands, tape, markets_idx, d=15, cap=50.0, size_frac=0.5, fee_rate=0.03, slip=0.0, max_fills=1, min_gap_s=0,
             scan_s=0, ttl=60, fee_col=None):
    """cands: DataFrame with market_id, side(1=YES,0=NO), si, wc (play wallclock), limit, p_side, and any carry-over cols.
    Signal ts = wc + d.  Fill = first print in direction with ts >= sig+1 (strictly after the signal second); if scan_s>0 we
    scan prints within scan_s seconds for the first with price<=limit, else only the first print counts (PREREG).
    Returns fills DataFrame (one row per fill) with pnl columns."""
    c = cands.copy()
    c["sig_ts"] = c.wc.values.astype(np.int64) + int(d)
    idx = tape.first_at_or_after(c.market_id.values, c.side.values, c.sig_ts.values + 1)
    c["pi"] = idx
    c = c[c.pi >= 0].copy()
    if scan_s > 0:
        # advance to first print within window with price<=limit (still one print = one candidate fill)
        pi = c.pi.values.copy(); lim = c.limit.values; st = c.sig_ts.values + 1
        for _ in range(200):
            bad = (tape.price[pi] > lim)
            nxt = pi + 1
            okn = (nxt < len(tape.key)) & bad
            okn &= (tape.key[np.minimum(nxt, len(tape.key) - 1)] == tape.key[pi]) & (tape.ts[np.minimum(nxt, len(tape.key) - 1)] <= st + scan_s)
            if not okn.any(): break
            pi = np.where(okn, nxt, pi)
        c["pi"] = pi
    c["price"] = tape.price[c.pi.values]; c["psize"] = tape.size[c.pi.values]; c["fill_ts"] = tape.ts[c.pi.values]
    c = c[(c.price <= c.limit.values) & (c.fill_ts - c.sig_ts <= ttl)].copy()
    # one fill per print per (market,side); chronological by si; cap number of fills per market-side
    c = c.sort_values(["market_id", "side", "si"], kind="stable")
    c = c.drop_duplicates(["market_id", "side", "pi"], keep="first")
    if min_gap_s:
        keep = np.ones(len(c), bool); last = {}
        for i, (k, ts) in enumerate(zip(zip(c.market_id.values, c.side.values), c.sig_ts.values)):
            if k in last and ts - last[k] < min_gap_s: keep[i] = False
            else: last[k] = ts
        c = c[keep]
    c["nth"] = c.groupby(["market_id", "side"]).cumcount()
    c = c[c.nth < max_fills].copy()
    px = np.minimum(c.price.values + slip, 0.999)
    shares = np.minimum(cap / px, size_frac * c.psize.values)
    c["shares"] = shares; c["px"] = px
    return c


def settle(c, markets, fee_rate=0.03, use_market_fee=False):
    yf = markets.set_index("market_id").yes_final
    y = c.market_id.map(yf).values.astype(float)
    out = np.where(c.side.values == 1, y, 1 - y)
    if use_market_fee:
        fr = c.market_id.map(markets.set_index("market_id").fee_rate).fillna(0.0).values
    else:
        fr = fee_rate
    fee = fr * c.px.values * (1 - c.px.values)
    c = c.copy()
    c["outcome"] = out
    c["fee_rate_used"] = fr
    c["fee_ps"] = fee
    c["pnl_ps"] = out - c.px.values - fee
    c["pnl"] = c.shares.values * c.pnl_ps.values
    c["cost"] = c.shares.values * c.px.values
    return c[~np.isnan(c.outcome)]


def daily_stats(t, all_days, ycol="pnl", gcol="espn_id", n_boot=0):
    """t: trades with pnl, day, espn_id, shares.  all_days: all game days of the split (zero-filled)."""
    if len(t) == 0:
        return dict(n=0)
    d = t.groupby("day")[ycol].sum().reindex(all_days, fill_value=0.0)
    mu, sd = d.mean(), d.std(ddof=1)
    gp = t.groupby(gcol)[ycol].sum()
    G = t[gcol].nunique()
    # game-clustered t over ALL games of the split would need zeros; use traded-games cluster t on pnl sums
    tg = gp.mean() / (gp.std(ddof=1) / np.sqrt(len(gp))) if len(gp) > 2 and gp.std(ddof=1) > 0 else np.nan
    sh = t.shares.sum()
    r = dict(n=len(t), games=G, days_traded=int(t.day.nunique()), n_days=len(all_days), trades_per_day=len(t) / len(all_days),
             pnl=t[ycol].sum(), pnl_per_day=mu, c_per_share=100 * t[ycol].sum() / sh if sh else np.nan,
             win_rate=float((t.pnl > 0).mean()), sharpe200=mu / sd * np.sqrt(200) if sd > 0 else np.nan,
             sharpe252=mu / sd * np.sqrt(252) if sd > 0 else np.nan, sharpe365=mu / sd * np.sqrt(365) if sd > 0 else np.nan,
             t_game=tg, worst_game=gp.min(), best_game=gp.max(), cost_per_day=t.cost.sum() / len(all_days),
             pnl_ex_top10=t[~t[gcol].isin(gp.sort_values(ascending=False).index[:10])][ycol].sum(), avg_px=float((t.px * t.shares).sum() / sh))
    return r
