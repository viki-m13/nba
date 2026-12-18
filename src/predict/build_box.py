#!/usr/bin/env python3
"""Combined player box table (2024-25 .. latest) with game tip time: /home/user/nbadata/predict/box.parquet"""
import glob, pandas as pd
R = '/home/user/nbadata/predict'; E = '/home/user/nbadata/espn'
bx = [pd.read_parquet(f'{E}/corpus/player_box.parquet')]
for d in ('espn_prev', 'espn_ext'):
    bx += [pd.read_parquet(x) for x in sorted(glob.glob(f'{R}/{d}/shards/box_*.parquet'))]
b = pd.concat(bx, ignore_index=True)
b['espn_id'] = b.espn_id.astype(str)
b = b.drop_duplicates(['espn_id', 'athlete_id'])
gs = [pd.read_parquet(f'{E}/corpus/games.parquet')]
for d in ('espn_prev', 'espn_ext'): gs += [pd.read_parquet(x) for x in sorted(glob.glob(f'{R}/{d}/shards/games_*.parquet'))]
g = pd.concat(gs, ignore_index=True); g['espn_id'] = g.espn_id.astype(str); g = g.drop_duplicates('espn_id')
dd = g['date'].combine_first(g['date_utc']) if 'date' in g else g['date_utc']
g['tip'] = pd.to_datetime(dd, utc=True).astype('datetime64[s, UTC]').astype('int64')
b = b.merge(g[['espn_id', 'tip', 'h_id', 'a_id', 'h_abbr', 'a_abbr']], on='espn_id', how='inner')
b['team_id'] = b.team_id.astype(int)
b['home'] = (b.team_id == b.h_id.astype(int))
b = b.sort_values(['tip', 'espn_id']).reset_index(drop=True)
b.to_parquet(f'{R}/box.parquet', index=False)
print(b.shape, b.espn_id.nunique(), b.dnp.mean(), b.tip.min(), b.tip.max()); print(b.head(3).T)
