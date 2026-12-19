#!/usr/bin/env python3
"""Per-league tables, random-side null, losses with causes, coverage, capacity by stratum -> CSVs in results/allsports"""
import sys, os, json
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(__file__))
from sim import *
S = pd.read_csv(f'{R}/strata_summary.csv'); T = pd.read_csv(f'{R}/trades_selected_d35.csv'); gm = pd.DataFrame(json.load(open(f'{D}/gamemeta.json')))
pd.set_option('display.width', 220); pd.set_option('display.max_columns', 40)
# per league x stratum (chosen configs, VAL+TEST)
rows = []
for (lg, st), x in T.groupby(['league', 'stratum']):
    rows.append(dict(league=lg, stratum=st, n=len(x), win=x.win.mean(), cps=100 * x.pnl_sh.mean(), usd=(x.shares * x.pnl_sh).sum(), avg_px=x.px.mean(), hold_med_min=x.hold_min.median()))
PL = pd.DataFrame(rows).sort_values(['stratum', 'n'], ascending=[True, False]); PL.to_csv(f'{R}/per_league.csv', index=False); print(PL.round(3).to_string())
# random-side null
out = []
for st, x in T.groupby(['sport', 'stratum']):
    c = np.minimum(1 - x.px + SLIP, 0.999); f2 = x.rate * c * (1 - c); pr = 0.5 * x.pnl_sh + 0.5 * ((1 - x.win) - c - f2)
    out.append(dict(sport=st[0], stratum=st[1], n=len(x), real_cps=100 * x.pnl_sh.mean(), random_side_cps=100 * pr.mean()))
pd.DataFrame(out).to_csv(f'{R}/random_side_null.csv', index=False); print(pd.DataFrame(out).round(2).to_string())
# all sims, all splits, chosen configs: losses and causes
ch = json.load(open(f'{R}/chosen_configs.json')); base = pd.read_parquet(f'{D}/sim_d35_s0.parquet'); L = []
games = {g['key']: g for g in load()}
for g in games.values():
    if g['league'] in SOCCER: soccer_pre(g)
for k, v in ch.items():
    sp, st = k.split('|'); _, e, m, n = v; x = base[(base.sport == sp) & (base.stratum == st) & (base.edge == e) & (base.mult == m)]
    L.append(x)
A = pd.concat(L) if L else pd.DataFrame(); A.to_csv(f'{R}/trades_all_splits_chosen_d35.csv', index=False)
loss = A[A.win == 0].copy(); causes = []
for r in loss.itertuples():
    g = games[r.game]; mk = [m for m in g['markets'] if m['conditionId'] == r.cond][0]
    if g['league'] in SOCCER: fin = f"reg {g['reg']} 1H {g['h1']}"; dec = any(x[1] < y[1] or x[2] < y[2] for x, y in zip(g['sx']['goals'][1:], g['sx']['goals'][:-1]))
    else:
        ev = g['tl']['ev']; fin = f"final {g['tl']['hs']}-{g['tl']['as_']}"; dec = any((a[3] + a[4]) < (b[3] + b[4]) for a, b in zip(ev[1:], ev[:-1]))
    causes.append(dict(league=r.league, game=r.game, stratum=r.stratum, split=r.split, question=mk['question'], line=r.line, side=r.side, p=r.p, px=r.px, shares=r.shares, usd_loss=r.shares * r.pnl_sh,
                       final=fin, score_ever_decreased_in_ESPN=dec, cause=('lock reversed (score correction)' if (r.kind == 'lock' and dec) else ('lock failed: unexplained (check hand)' if r.kind == 'lock' else 'model miss (near-lock)'))))
C = pd.DataFrame(causes).sort_values('usd_loss') if causes else pd.DataFrame(); C.to_csv(f'{R}/losses.csv', index=False); print(C.head(15).round(3).to_string() if len(C) else 'no losses')
print('losses per stratum (all splits):'); print(A.groupby(['sport', 'stratum']).agg(n=('win', 'size'), losses=('win', lambda s: int((s == 0).sum()))).to_string())
# coverage
cov = []
for lg in sorted(set(gm.league)):
    cov.append(dict(league=lg, games_with_espn=int((gm.league == lg).sum())))
games_all = json.load(open(f'{D}/games.json')); allc = pd.Series([g['league'] for g in games_all]).value_counts()
cv = pd.DataFrame(cov); cv['polymarket_games'] = cv.league.map(allc); cv['share'] = cv.games_with_espn / cv.polymarket_games; cv.to_csv(f'{R}/coverage.csv', index=False); print(cv.round(2).to_string())
# DEV/VAL/TEST date ranges
gm2 = pd.DataFrame(json.load(open(f'{D}/gamemeta.json'))); print(gm2.groupby(['sport', 'split']).day.agg(['min', 'max', 'nunique']).to_string())
