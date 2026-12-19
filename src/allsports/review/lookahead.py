import sys, os, json, numpy as np, pandas as pd
sys.path.insert(0, '/home/user/nba/src/allsports')
import sim
t = pd.read_csv('/home/user/nba/results/allsports/trades_selected_d35.csv')
t = t[(t.sport=='soccer') & t.stratum.isin(['over_lock','1h_over_lock','btts_lock'])].copy()
rows = []
for lg, g in t.groupby('league'):
    F, _ = sim.load_fills(lg)
    for _, r in g.iterrows():
        tr = F.get(r.cond)
        if tr is None: continue
        side = int(r.side); m, px = sim.eff(tr, side)
        ts = tr['ts'][m]; p = px[m]
        tg = r.t_sig - 35  # ESPN goal wallclock
        pre = p[(ts >= tg-300) & (ts < tg-15)]
        # first time market traded >=0.97 on our side after tg-600
        hi = ts[(ts >= tg-600) & (p >= 0.97)]
        t97 = hi[0]-tg if len(hi) else np.nan
        # median price of prints in [fill-60, fill) and (fill, fill+60]
        b = p[(ts >= r.t_fill-60) & (ts < r.t_fill)]; a = p[(ts > r.t_fill) & (ts <= r.t_fill+120)]
        rows.append(dict(lg=lg, stratum=r.stratum, px=r.px, pre_med=np.median(pre) if len(pre) else np.nan,
                         t97=t97, fill_after_goal=r.t_fill-tg, before_med=np.median(b) if len(b) else np.nan,
                         after_med=np.median(a) if len(a) else np.nan, n_pre=len(pre)))
R = pd.DataFrame(rows); R.to_csv('/tmp/claude-0/s/032223150655/scratchpad/lookahead.csv', index=False)
print(len(R))
q=[10,25,50,75,90]
print('time market first trades >=97c, relative to ESPN goal time (s):', np.nanpercentile(R.t97,q).round(0))
print('our fill time relative to ESPN goal (s):', np.percentile(R.fill_after_goal,q).round(0))
print('share where market first hit >=97c AFTER our fill:', ((R.t97 > R.fill_after_goal) | R.t97.isna()).mean().round(3))
print('pre-goal median price vs our fill: median pre', R.pre_med.median().round(3), ' median fill', R.px.median().round(3))
print('share fills within 3c of pre-goal median price:', ((R.px - R.pre_med).abs() < 0.03).mean().round(3))
print('median print price 60s before fill', R.before_med.median().round(3), ' 120s after fill', R.after_med.median().round(3))
