#!/usr/bin/env python3
"""Point-in-time availability feature: value (above-average game-score minutes) of rotation players who sat out the team's PREVIOUS game
(publicly knowable at any decision time: the previous box score).  Not the true injury report (no historical timestamped source) - a conservative proxy.
Output /home/user/nbadata/predict/avail.parquet (espn_id, h_out, a_out) and avail_coef.json (margin pts per unit, fit on games before 2025-10-01)."""
import json, numpy as np, pandas as pd
R = '/home/user/nbadata/predict'
b = pd.read_parquet(f'{R}/box.parquet')
b = b[b.tip > 0].copy()
b['played'] = (~b.dnp.astype(bool)) & (b.minutes > 0)
b['gs'] = b.pts + 0.4 * b.fgm - 0.7 * b.fga + 0.7 * b.oreb + 0.3 * b.dreb + b.stl + 0.7 * b.ast + 0.7 * b.blk - 0.4 * b.pf - b.tov
b['gs'] = b.gs.where(b.played)
# team game list
tg = b.groupby(['team_id', 'espn_id']).tip.first().reset_index().sort_values(['team_id', 'tip'])
tg['prev_game'] = tg.groupby('team_id').espn_id.shift(1)
rows = []
bi = {k: d for k, d in b.groupby(['team_id'])}
lg_pm = (b[b.played].gs.sum() / b[b.played].minutes.sum())
for team, d in tg.groupby('team_id'):
    tb = bi[(team,)] if (team,) in bi else bi.get(team)
    gl = d.espn_id.tolist(); tips = d.tip.tolist()
    byg = {e: x for e, x in tb.groupby('espn_id')}
    for i in range(3, len(gl)):
        prev = byg[gl[i - 1]]; played_prev = set(prev[prev.played].athlete_id)
        hist = pd.concat([byg[e] for e in gl[max(0, i - 10):i - 1]])    # games before the previous one
        hp = hist[hist.played]
        agg = hp.groupby('athlete_id').agg(mn=('minutes', 'mean'), g=('minutes', 'size'), gs=('gs', 'sum'), mt=('minutes', 'sum'))
        agg = agg[(agg.mn >= 15) & (agg.g >= 3)]
        miss = agg[~agg.index.isin(played_prev)]
        val = ((miss.gs / miss.mt) - lg_pm) * miss.mn      # per-game game-score points above average, in minutes
        rows.append(dict(team_id=team, espn_id=gl[i], out_val=float(val.clip(lower=0).sum()), out_n=len(miss), out_min=float(miss.mn.sum())))
a = pd.DataFrame(rows)
g = pd.read_parquet(f'{R}/team_features.parquet')[['espn_id', 'h_id', 'a_id', 'tip', 'margin', 'pre_margin']]; g['espn_id'] = g.espn_id.astype(str)
a['espn_id'] = a.espn_id.astype(str)
h = a.rename(columns={'team_id': 'h_id', 'out_val': 'h_out', 'out_n': 'h_n', 'out_min': 'h_min'})
x = g.merge(h[['espn_id', 'h_id', 'h_out', 'h_n', 'h_min']], on=['espn_id', 'h_id'], how='left')
aw = a.rename(columns={'team_id': 'a_id', 'out_val': 'a_out', 'out_n': 'a_n', 'out_min': 'a_min'})
x = x.merge(aw[['espn_id', 'a_id', 'a_out', 'a_n', 'a_min']], on=['espn_id', 'a_id'], how='left')
x['d_out'] = x.a_out - x.h_out   # positive = away team missing more -> helps home
cut = pd.Timestamp('2025-10-01', tz='UTC').timestamp()
tr = x[(x.tip < cut) & x.d_out.notna()].copy(); tr['res'] = tr.margin - tr.pre_margin
beta = (tr.d_out * tr.res).sum() / (tr.d_out ** 2).sum(); n = len(tr)
se = np.sqrt(((tr.res - beta * tr.d_out) ** 2).sum() / (n - 1) / (tr.d_out ** 2).sum())
print('train n', n, 'beta (margin pts per unit d_out)', round(beta, 3), 'se', round(se, 3), 'sd d_out', tr.d_out.std())
json.dump(dict(beta=float(beta), se=float(se), n=n), open(f'{R}/avail_coef.json', 'w'))
x.to_parquet(f'{R}/avail.parquet', index=False)
