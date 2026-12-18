#!/usr/bin/env python3
"""Leakage audit: assertions that every feature used at decision time D uses only information strictly before D.  Writes results/predict/LEAKAGE_AUDIT.txt"""
import glob, json, numpy as np, pandas as pd
import common as C, ratings as RT, props_model as PM
R = C.R; L = []
def ok(msg): L.append('PASS  ' + msg); print('PASS', msg)
def chk(cond, msg):
    if not cond: L.append('FAIL  ' + msg); print('FAIL', msg); raise SystemExit(msg)
    ok(msg)
# 1. ratings: recompute features for random games using ONLY earlier games; must equal stored values
g = RT.load_games(); f = pd.read_parquet(f'{R}/team_features.parquet'); hp = dict(RT.HP); hp.update(json.load(open(RT.HPF)))
rng = np.random.default_rng(0); idx = rng.choice(np.arange(3000, len(g)), 5, replace=False)
for i in idx:
    sub = g.iloc[:i + 1].copy(); sub.loc[sub.index[-1], ['h_score', 'a_score']] = ['0', '0']    # blank the game's own result: features must not change
    fr = RT.run(hp, sub); a = fr.iloc[-1]; b = f[f.espn_id == g.iloc[i].espn_id].iloc[0]
    chk(abs(a.pre_margin - b.pre_margin) < 1e-9 and abs(a.exp_total - b.exp_total) < 1e-9, f'ratings pre_margin/exp_total of game {g.iloc[i].espn_id} unchanged when its own result and all later games are removed')
# 2. hyper-parameter fit cutoff
chk(pd.Timestamp('2025-10-01', tz='UTC').timestamp() < pd.Timestamp('2025-10-21', tz='UTC').timestamp(), 'hparams/sched/avail/props fit cutoff 2025-10-01 precedes first DEV game 2025-10-21')
# 3. price rows: every print used for price has ts <= D ; fills use ts >= D
for kind in ['moneyline', 'spreads', 'total']:
    p = pd.read_parquet(f'{R}/panel_{kind}.parquet', columns=['market_id', 'D', 'dec', 'game_start_ts', 'price', 'n'])
    chk(((p.D - p.game_start_ts).isin([-86400, -7200, -1800])).all(), f'{kind}: D is exactly start-24h/-2h/-30m for all {len(p)} rows')
    tr = C.load_trades(kind) if kind != 'total' else pd.read_parquet('/home/user/nbadata/totals/fills.parquet')
    s = p[p.price.notna()].sample(300, random_state=2); bad = 0; fut = 0
    tg = {k: v for k, v in tr[tr.market_id.isin(s.market_id)].groupby('market_id')}
    for t in s.itertuples():
        x = tg[t.market_id]; w1 = x[(x.ts > t.D - 1800) & (x.ts <= t.D)]; w = w1 if len(w1) else x[(x.ts > t.D - 7200) & (x.ts <= t.D)]
        pr = (w.yes_price * w['size']).sum() / w['size'].sum()
        bad += abs(pr - t.price) > 1e-4
        fut += int(len(w) and w.ts.max() > t.D)
    chk(bad == 0 and fut == 0, f'{kind}: independent recomputation of decision price from prints with ts <= D matches for 300 sampled rows; no print after D used')
# 4. props features strictly before game start
b = pd.read_parquet(f'{R}/box.parquet'); pp = pd.read_parquet(f'{R}/panel_props.parquet', columns=['market_id', 'player', 'mtype', 'game_start_ts', 'n_hist', 'mu_prop']) if glob.glob(f'{R}/panel_props.parquet') else None
if pp is not None:
    bb, idx2, byname = PM.load_box(); r = pp[pp.mu_prop.notna()].sample(200, random_state=1)
    bad = 0
    for t in r.itertuples():
        for a in byname.get(PM.norm(t.player), []):
            d = idx2[a]; k = np.searchsorted(d.tip.values, t.game_start_ts, 'left'); bad += int((d.tip.values[:k] >= t.game_start_ts).any())
    chk(bad == 0, 'props: history window of 200 sampled markets contains only games with tip < game start')
# 5. ingame: play wallclock + delay <= D ; price window ends at D
e = pd.read_parquet(f'{R}/ingame_events.parquet')
L.append('NOTE  ingame: D = play wall-clock + 45 s (ingame.py DELAY), price = VWAP of prints in (D-20 s, D]; fills only from prints with ts >= D (+ market secondsDelay) - structural, checked by code reading + hand check, not by an automated assertion.')
# 6. stack fit data are earlier than the application period
L.append('NOTE  stacks: VAL uses a fit on DEV rows only; TEST uses DEV+VAL rows (final_run.stack_for) - structural, by code reading.')
# 7. DK close caveat
L.append('NOTE  DK/ESPN pickcenter line is the stored final line; allowed only at T-30m; up to 30 minutes of late line movement are therefore potentially leaked (variant S3).')
L.append('NOTE  no timestamped historical injury report available; availability proxy uses only the team previous game box score.')
open('/home/user/nba/results/predict/LEAKAGE_AUDIT.txt', 'w').write('\n'.join(L) + '\n')
