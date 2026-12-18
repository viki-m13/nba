"""Decision-time market prices and conservative fill simulation from real Polymarket trade rows (ts, market_id, yes_price, size, tby)."""
import numpy as np, pandas as pd

DECISIONS = {'T24h': -24 * 3600, 'T2h': -2 * 3600, 'T30m': -30 * 60}


def decision_prices(trades, mk, offsets=DECISIONS, win1=1800, win2=7200):
    """trades sorted by (market_id, ts). mk: DataFrame(market_id, game_start_ts). Returns long table market_id, dec, D, price, n, last_ts.
    price = size-weighted mean of yes_price over trades in (D-win1, D]; if none, over (D-win2, D]."""
    t = trades.sort_values(['market_id', 'ts'])
    ids = t.market_id.values; ts = t.ts.values.astype('int64'); p = t.yes_price.values.astype('float64'); s = t['size'].values.astype('float64')
    cs = np.r_[0, np.cumsum(s)]; cps = np.r_[0, np.cumsum(s * p)]
    starts = np.searchsorted(ids, mk.market_id.values, 'left'); ends = np.searchsorted(ids, mk.market_id.values, 'right')
    out = []
    for lab, off in offsets.items():
        D = mk.game_start_ts.values.astype('int64') + off
        for w in (win1, win2):
            res = np.full(len(mk), np.nan); nn = np.zeros(len(mk), int); last = np.full(len(mk), np.nan)
            for i in range(len(mk)):
                a, b = starts[i], ends[i]
                if a == b: continue
                lo = a + np.searchsorted(ts[a:b], D[i] - w, 'right'); hi = a + np.searchsorted(ts[a:b], D[i], 'right')
                if hi > lo:
                    res[i] = (cps[hi] - cps[lo]) / (cs[hi] - cs[lo]); nn[i] = hi - lo
                if hi > a: last[i] = ts[hi - 1]
            if w == win1: r1, n1, l1 = res, nn, last
            else: r2, n2 = res, nn
        price = np.where(np.isnan(r1), r2, r1)
        out.append(pd.DataFrame(dict(market_id=mk.market_id.values, dec=lab, D=D, price=price, n=np.where(np.isnan(r1), n2, n1), last_ts=l1,
                                     src=np.where(np.isnan(r1), 'w2', 'w1'))))
    return pd.concat(out, ignore_index=True)
