#!/usr/bin/env python3
"""Fill + cost simulation from REAL Polymarket taker rows.  Pure functions; frozen into SPEC (sha256)."""
import numpy as np, pandas as pd

SLIP = 0.005; BUF = 0.01; FILL_FRAC = 0.5; MIN_SH = 5
T_FEE2 = pd.Timestamp('2026-07-10', tz='UTC').timestamp(); T_FEE1 = pd.Timestamp('2026-02-18', tz='UTC').timestamp()


def fee_rate(start_ts, dev_haircut=True):
    """conservative taker-fee coefficient by game start: 0.05 from 2026-07-10; 0.03 otherwise (0.03 haircut also in the free pre-2026-02-18 era)"""
    return 0.05 if start_ts >= T_FEE2 else 0.03


def fee(p, rate):
    return rate * p * (1 - p)


class TradeIndex:
    """per-market sorted numpy arrays of taker rows"""
    def __init__(self, tr):
        t = tr.sort_values(['market_id', 'ts'])
        self.id = t.market_id.values; self.ts = t.ts.values.astype('int64'); self.p = t.yes_price.values.astype('float64')
        self.sz = t['size'].values.astype('float64'); self.tby = t.tby.values.astype(bool)
    def slice(self, mid):
        a = np.searchsorted(self.id, mid, 'left'); b = np.searchsorted(self.id, mid, 'right'); return a, b


def tick_floor(x, tick=0.01):
    return np.floor(x / tick + 1e-9) * tick


def limit_price(q_side, rate, mode):
    """limit (cost per share) for buying a side whose model prob is q_side. taker: q - fee(L) - slip - buf (solved by 2 iterations); maker: q - buf (no fee, no slip)."""
    if mode == 'maker': return q_side - BUF
    L = q_side - SLIP - BUF
    for _ in range(3): L = q_side - SLIP - BUF - fee(L, rate)
    return L


def try_fill(ix, mid, D, start, side, L, shares, mode, rate, tick=0.01, win_taker=60):
    """side: 'yes' or 'no'. L: max cost/share for the side.  Returns (filled_shares, avg_cost_per_share_incl_slip, fee_total) or None.
    taker : first real taker rows in our direction in [D, D+win_taker] at price<=L (we lift the same resting liquidity); <=50% of each row; +SLIP; fee at fill price.
    maker : resting bid at L until start-300 s; filled by opposite-direction takers trading strictly through L (price <= L - tick); at price L; no fee."""
    a, b = ix.slice(mid)
    if a == b: return None
    ts = ix.ts[a:b]; p = ix.p[a:b]; sz = ix.sz[a:b]; tby = ix.tby[a:b]
    if mode == 'taker':
        lo = np.searchsorted(ts, D, 'left'); hi = np.searchsorted(ts, D + win_taker, 'right')
    else:
        lo = np.searchsorted(ts, D, 'left'); hi = np.searchsorted(ts, start - 300, 'right')
    if hi <= lo: return None
    ts, p, sz, tby = ts[lo:hi], p[lo:hi], sz[lo:hi], tby[lo:hi]
    cost = p if side == 'yes' else 1 - p                    # cost/share of OUR side at that print
    if mode == 'taker':
        ok = (tby if side == 'yes' else ~tby) & (cost <= L + 1e-9)    # taker bought our side => resting ask of our side existed at cost
    else:
        ok = ((~tby) if side == 'yes' else tby) & (cost <= L - tick + 1e-9)   # takers selling our side traded through our bid
    idx = np.nonzero(ok)[0]
    if len(idx) == 0: return None
    need = shares; got = 0.0; spend = 0.0
    for i in idx:
        take = min(need, FILL_FRAC * sz[i])
        if take <= 0: continue
        c = cost[i] if mode == 'taker' else L
        got += take; spend += take * c; need -= take
        if need <= 1e-9 or mode == 'taker': break           # taker: single print only (conservative: one price, one row)
    if got < MIN_SH: return None
    avg = spend / got
    if mode == 'taker':
        f = fee(avg, rate) * got; avg += SLIP
    else: f = 0.0
    return got, avg, f


def kelly_stake(q, c, bankroll, frac=0.25, cap=50.0):
    if c >= q: return 0.0
    f = frac * (q - c) / (1 - c)
    return float(min(f * bankroll, cap))
