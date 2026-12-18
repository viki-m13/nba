#!/usr/bin/env python3
"""Trade simulation driver (frozen).  simulate(rows, ix, qcol, mode, ...) -> trades DataFrame.  Stakes: 0.25-Kelly on a fresh $10k monthly account,
<= $50 per market, <= $100 per game, >=5 shares; fills ONLY from real taker rows after the decision time (sim.try_fill)."""
import numpy as np, pandas as pd
import sim as S

BANK = 10_000.0; CAP_MKT = 50.0; CAP_GAME = 100.0; KFRAC = 0.25


def simulate(rows, ix, qcol, mode, seed=0, null=None, min_edge=0.0):
    """rows: panel rows (one per market x dec) with price, qcol (prob YES), yes_final, game_start_ts, D, fee_rate_mkt, event_slug.
    null: None | 'randside' (random side, same |edge|) | 'fav' (buy side priced >0.5 at market, taker) ."""
    rng = np.random.default_rng(seed)
    out = []; game_spent = {}
    r = rows[rows[qcol].notna() & rows.price.notna()].sort_values('D')
    for t in r.itertuples():
        q = getattr(t, qcol); p = t.price
        rate = S.fee_rate(t.game_start_ts)
        tick = 0.01
        if null == 'fav':
            side = 'yes' if p >= 0.5 else 'no'; qs = (p if side == 'yes' else 1 - p) + 0.02   # nominal edge only used for sizing
        else:
            side = 'yes' if q >= p else 'no'
            if null == 'randside': side = 'yes' if rng.random() < 0.5 else 'no'
            qs = q if side == 'yes' else 1 - q
            if null == 'randside':
                e = abs(q - p); qs = (p if side == 'yes' else 1 - p) + e
        ps = p if side == 'yes' else 1 - p
        if qs - ps < min_edge: continue
        L = S.tick_floor(S.limit_price(qs, rate, 'maker' if mode == 'maker' else 'taker'), tick)
        if null == 'fav': L = min(0.97, ps + 0.03)
        if L < 0.05 or L > 0.97: continue
        stake = min(KFRAC * max(qs - L, 0.0) / (1 - L) * BANK, CAP_MKT)
        if null == 'fav': stake = 20.0
        room = CAP_GAME - game_spent.get(t.event_slug, 0.0)
        stake = min(stake, room)
        sh = stake / L
        if sh < S.MIN_SH: continue
        f = S.try_fill(ix, t.market_id, t.D, t.game_start_ts, side, L, sh, mode, rate, tick)
        if f is None: continue
        got, avg, fee_total = f
        cost = got * avg + fee_total
        won = (t.yes_final == 1.0) if side == 'yes' else (t.yes_final == 0.0)
        pnl = got * (1.0 if won else 0.0) - cost
        game_spent[t.event_slug] = game_spent.get(t.event_slug, 0.0) + cost
        out.append(dict(market_id=t.market_id, event_slug=t.event_slug, game_date=t.game_date, mtype=t.mtype, dec=t.dec, mode=mode, side=side, price_ref=ps,
                        q_side=qs, L=L, shares=got, avg_cost=avg, fee=fee_total, cost=cost, won=bool(won), pnl=pnl, D=t.D))
    return pd.DataFrame(out)


def summarize(tr, label=''):
    if tr is None or len(tr) == 0: return dict(label=label, n=0)
    d = tr.copy(); d['month'] = d.game_date.str[:7]
    day = d.groupby('game_date').pnl.sum() / 10_000.0
    mon = d.groupby('month').pnl.sum() / 10_000.0
    res = dict(label=label, n=len(d), games=d.event_slug.nunique(), win=d.won.mean(), cost=d.cost.sum(), pnl=d.pnl.sum(), roi=d.pnl.sum() / d.cost.sum(),
               pnl_per_share=(d.pnl.sum() / d.shares.sum()), sharpe=(day.mean() / day.std() * np.sqrt(200)) if len(day) > 5 and day.std() > 0 else np.nan,
               worst_month=mon.min(), trades_per_day=len(d) / max(1, d.game_date.nunique()))
    return res
