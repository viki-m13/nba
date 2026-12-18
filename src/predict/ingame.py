#!/usr/bin/env python3
"""In-game event panel (periods 1-3 only): scoring-run triggers and control snapshots.  Market price = size-weighted last-trade VWAP of REAL moneyline taker rows
in (D-90 s, D], D = play wallclock + DELAY (>=30 s, default 45).  Model = frozen espn.wp.win_prob with p0 = Polymarket pregame price (T30m, else T2h)."""
import sys
import numpy as np, pandas as pd
sys.path.insert(0, '/home/user/nba/src/espn')
import wp
import common as C
R = C.R; DELAY = 45
S = pd.read_parquet('/home/user/nbadata/totals/states.parquet')
P = pd.read_parquet(f'{R}/panel_moneyline.parquet')
gt = pd.read_parquet(f'{R}/gt.parquet')
import glob
tr = C.load_trades('moneyline')
ml = pd.read_parquet(f'{R}/markets_ml.parquet'); ml = ml[ml.mtype == 'moneyline'][['market_id', 'event_slug']]
tr = tr.merge(ml, on='market_id').sort_values(['market_id', 'ts'])
mk_by_slug = ml.set_index('event_slug').market_id.to_dict()
ids = tr.market_id.values; ts = tr.ts.values.astype('int64'); pp = tr.yes_price.values.astype('float64'); sz = tr['size'].values.astype('float64')
cs = np.r_[0, np.cumsum(sz)]; cps = np.r_[0, np.cumsum(sz * pp)]
# pregame p0 (home prob) from market
p0 = P[P.dec.isin(['T30m', 'T2h'])].sort_values('dec', ascending=False).drop_duplicates(['event_slug']) if False else None
pm = P[P.dec == 'T30m'].set_index('event_slug').price; pm2 = P[P.dec == 'T2h'].set_index('event_slug').price
rows = []
for r in gt[gt.period.isin(['DEV', 'VAL', 'TEST'])].itertuples():
    slug = r.event_slug; mid = mk_by_slug.get(slug)
    if mid is None: continue
    pa = pm.get(slug, np.nan)
    if not pa == pa: pa = pm2.get(slug, np.nan)
    if not pa == pa: continue
    ph0 = 1 - pa
    g = S[S.espn_id == r.espn_id]
    if len(g) < 100: continue
    g = g[g.period <= 3].sort_values('seq')
    el = g.game_sec_elapsed.values.astype(float); mg = g.margin.values.astype(float); wc = g.wallclock_ts.astype('int64').values
    a, b = np.searchsorted(ids, mid, 'left'), np.searchsorted(ids, mid, 'right')
    if a == b: continue
    cand = []; last_trig = -1e9; ctl_marks = [600, 1200, 1800, 2200]; used = set()
    for i in range(len(g)):
        j = np.searchsorted(el, el[i] - 180, 'right') - 1
        if j < 0: continue
        run = mg[i] - mg[j]
        if abs(run) >= 8 and el[i] - last_trig >= 240:
            cand.append((i, 'run', run)); last_trig = el[i]
        for k, mkq in enumerate(ctl_marks):
            if k not in used and el[i] >= mkq:
                used.add(k); cand.append((i, 'ctl', run))
    if not cand: continue
    sel = g.iloc[[c[0] for c in cand]]
    q = wp.win_prob(sel.margin.values.astype(float), sel.t.values.astype(float), sel.period.values.astype(float), np.full(len(sel), ph0),
                    sel.poss_home.values.astype(float), sel.ft_owed_home.values.astype(float), sel.poss_pending.values.astype(float))
    for (i, kind, run), qq, (_, s) in zip(cand, q, sel.iterrows()):
        D = int(s.wallclock_ts) + DELAY
        lo = a + np.searchsorted(ts[a:b], D - 20, 'right'); hi = a + np.searchsorted(ts[a:b], D, 'right')
        if hi <= lo: continue
        pyes = (cps[hi] - cps[lo]) / (cs[hi] - cs[lo])
        lo2 = hi; hi2 = a + np.searchsorted(ts[a:b], D + 60, 'right')
        pnext = (cps[hi2] - cps[lo2]) / (cs[hi2] - cs[lo2]) if hi2 > lo2 else np.nan
        rows.append(dict(event_slug=slug, espn_id=r.espn_id, period_lbl=r.period, game_date=r.game_date, kind=kind, run=run, D=D, mid=mid,
                         q_home=float(qq), p_home=1 - pyes, n=hi - lo, p_next_home=1 - pnext, margin=s.margin, t=s.t, per=s.period, poss=s.poss_home, p0=ph0,
                         home_win=r.home_win, start=r.start))
out = pd.DataFrame(rows); out.to_parquet(f'{R}/ingame_events.parquet', index=False)
print(out.shape, out.groupby(['period_lbl', 'kind']).size())
