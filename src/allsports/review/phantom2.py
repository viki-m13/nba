import sys, numpy as np, pandas as pd
sys.path.insert(0, '/home/user/nba/src/allsports')
from common import *; import sim
from load import load, soccer_pre, winner
games = [g for g in load(list(SOCCER)) if g['league'] in SOCCER]
for g in games: soccer_pre(g)
rows = []
for lg in SOCCER:
    F, done = sim.load_fills(lg)
    for g in [x for x in games if x['league'] == lg]:
        goals = g['sx']['goals']
        for mk in g['markets']:
            if mk['sportsMarketType'] != 'totals' or mk.get('line') is None: continue
            tr = F.get(mk['conditionId']); w = winner(mk)
            if tr is None or w is None: continue
            line = float(mk['line']); m, px = sim.eff(tr, 0); ts = tr['ts'][m]; p = px[m]; sz = tr['size'][m]
            if len(ts) < 20: continue
            espn_lock = [gg[0] for gg in goals if gg[1] + gg[2] > line][:1]
            last_evt = -1e9
            for j in range(len(ts)):
                if p[j] < 0.90 or ts[j] - last_evt < 600: continue
                k0 = np.searchsorted(ts, ts[j] - 120, 'left')
                if not (p[k0:j] <= 0.70).any(): continue
                last_evt = ts[j]
                win5 = (ts >= ts[j]) & (ts <= ts[j] + 300) & (p >= 0.85)
                span = ts[win5].max() - ts[win5].min() if win5.sum() else 0
                usd_hi = (sz[win5] * p[win5]).sum()
                near = [e for e in espn_lock if abs(e - ts[j]) <= 300]
                # would our strategy have filled? any print <= 0.955 between 35s and 55s after the jump
                fwin = (ts >= ts[j] + 30) & (ts <= ts[j] + 60) & (p <= 0.955) & (p >= 0.80)
                rows.append(dict(lg=lg, game=g['key'], line=line, espn=len(near) > 0, over_won=int(w == 0),
                                 n_hi=int(win5.sum()), span=span, usd_hi=usd_hi, fillable=bool(fwin.any()),
                                 fill_px=float(p[fwin][0]) if fwin.any() else np.nan))
R = pd.DataFrame(rows)
R['sust'] = (R.n_hi >= 3) & (R.span >= 30)
for name, sub in [('all jumps', R), ('sustained high price', R[R.sust])]:
    real = sub[sub.espn & (sub.over_won == 1)]; ph = sub[~sub.espn & (sub.over_won == 0)]
    print(f'{name}: real goal locks {len(real)}, phantom (no ESPN goal, Over lost) {len(ph)}, other {len(sub)-len(real)-len(ph)}')
    print(f'   phantom share {len(ph)/(len(real)+len(ph)):.3f}; fillable in 30-60s: real {real.fillable.mean():.2f} (px {real.fill_px.median():.3f}), phantom {ph.fillable.mean():.2f} (px {ph.fill_px.median():.3f})')
R.to_csv('/tmp/claude-0/s/032223150655/scratchpad/phantom2.csv', index=False)
print(R[~R.espn & (R.over_won == 0) & R.sust][['lg','game','line','n_hi','span','usd_hi','fill_px']].head(12).to_string())
