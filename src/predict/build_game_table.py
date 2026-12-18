#!/usr/bin/env python3
"""Join Polymarket games (moneyline markets) -> ESPN game (team ids + tip), point-in-time team features, DK closing line (ESPN pickcenter).
Output /home/user/nbadata/predict/gt.parquet  (one row per game).  Poly side convention: YES of moneyline = AWAY team."""
import glob, json, numpy as np, pandas as pd
R = '/home/user/nbadata/predict'; E = '/home/user/nbadata/espn'
P2E = dict(atl=1, bkn=17, bos=2, cha=30, chi=4, cle=5, dal=6, den=7, det=8, gsw=9, hou=10, ind=11, lac=12, lal=13, mem=29, mia=14, mil=15,
           min=16, nop=3, nyk=18, okc=25, orl=19, phi=20, phx=21, por=22, sac=23, sas=24, tor=28, uta=26, was=27)
m = pd.read_parquet(f'{R}/markets_ml.parquet')
ml = m[m.mtype == 'moneyline'].copy()
ml = ml[ml.game_date <= '2026-12-17']
ml['h_id'] = ml.home.map(P2E); ml['a_id'] = ml.away.map(P2E)
f = pd.read_parquet(f'{R}/team_features.parquet')
f['key'] = list(zip(f.h_id, f.a_id))
fi = {}
for r in f.itertuples(): fi.setdefault((r.h_id, r.a_id), []).append(r)
rows = []
for r in ml.itertuples():
    c = [x for x in fi.get((r.h_id, r.a_id), []) if abs(x.tip - r.game_start_ts) < 8 * 3600]
    if not c: continue
    x = min(c, key=lambda x: abs(x.tip - r.game_start_ts))
    rows.append(dict(event_slug=r.event_slug, game_date=r.game_date, away=r.away, home=r.home, start=r.game_start_ts, ml_id=r.market_id,
                     yes_final=r.yes_final, espn_id=x.espn_id))
g = pd.DataFrame(rows).drop_duplicates('event_slug')
g = g.merge(f.drop(columns=['key']), on='espn_id', how='left')
# DK closing lines
gm = pd.read_parquet(f'{E}/corpus/games.parquet')[['espn_id', 'pc_spread', 'pc_ou', 'pc_h_ml', 'pc_a_ml']]
ext = glob.glob(f'{R}/espn_ext/shards/games_*.parquet')
if ext:
    ge = pd.concat([pd.read_parquet(x) for x in ext])
    ge = ge.rename(columns={})[['espn_id', 'pc_spread', 'pc_ou', 'pc_h_ml', 'pc_a_ml']]
    gm = pd.concat([gm, ge[~ge.espn_id.isin(gm.espn_id)]])
g = g.merge(gm, on='espn_id', how='left')
def imp(ml):
    ml = np.asarray(ml, float); return np.where(ml < 0, -ml / (-ml + 100), 100 / (ml + 100))
ph, pa = imp(g.pc_h_ml), imp(g.pc_a_ml); g['dk_p_home'] = ph / (ph + pa)
g['home_win'] = 1 - g.yes_final   # yes = away
g['month'] = g.game_date.str[:7]
g['period'] = np.where(g.game_date < '2026-01-01', np.where(g.game_date >= '2025-10-01', 'DEV' if g.game_date.iloc[0] else 'DEV', 'DEV'), 'x')
g['period'] = np.select([g.game_date <= '2025-12-31', g.game_date <= '2026-06-30', g.game_date >= '2026-10-21'], ['DEV', 'VAL', 'TEST'], 'GAP')
g.to_parquet(f'{R}/gt.parquet', index=False)
print(g.shape, g.period.value_counts().to_dict(), 'dk coverage', g.dk_p_home.notna().groupby(g.period).mean().round(2).to_dict())
print(g[['home_win']].mean().to_dict(), g.groupby('period').apply(lambda d: pd.Series(dict(n=len(d), hw=d.home_win.mean()))).to_string())
