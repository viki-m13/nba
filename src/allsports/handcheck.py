#!/usr/bin/env python3
"""HAND_CHECK.txt: 3 trades per passing league traced to raw prints, ESPN timeline and official box score (leagues of PASSING strata; if none pass: best stratum, labelled)."""
import sys, os, json, datetime as dt
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(__file__))
from sim import *
S = pd.read_csv(f'{R}/strata_summary.csv'); T = pd.read_csv(f'{R}/trades_selected_d35.csv')
ps = S[S.PASS_d35 == True]; label = 'PASSING strata'
if len(ps) == 0: ps = S.sort_values('d35_vt_cps', ascending=False).head(2); label = 'NO STRATUM PASSED - best two by VAL+TEST cents/share, shown for audit only'
keys = set(zip(ps.sport, ps.stratum)); T = T[[(a, b) in keys for a, b in zip(T.sport, T.stratum)]]
games = {g['key']: g for g in load()}
for g in games.values():
    if g['league'] in SOCCER: soccer_pre(g)
f = open(f'{R}/HAND_CHECK.txt', 'w'); f.write(f'HAND CHECK - {label}\n\n')
fct = {}
def utc(t): return dt.datetime.fromtimestamp(t, dt.UTC).strftime('%Y-%m-%d %H:%M:%S')
for lg, x in T.groupby('league'):
    x = x.sample(min(3, len(x)), random_state=0); fl, _ = load_fills(lg)
    for r in x.itertuples():
        g = games[r.game]; mk = [m for m in g['markets'] if m['conditionId'] == r.cond][0]; tr = fl[r.cond]; E = {0: eff(tr, 0), 1: eff(tr, 1)}
        f.write('=' * 100 + f'\n{lg} | {g["key"]} | {mk["question"]} | type {mk["sportsMarketType"]} line {mk.get("line")} | stratum {r.stratum} ({r.kind}) | split {r.split}\n')
        f.write(f'kickoff {utc(g["kick"])} UTC ; outcomes {mk["outcomes"]} ; resolved prices {mk["outcomePrices"]} ; closedTime {mk["closedTime"]} ; fee rate used {r.rate}\n')
        if lg in SOCCER:
            sx = g['sx']; f.write(f'ESPN soccer: kickoff {utc(sx["K"])} HT {utc(sx["H1"]) if sx["H1"] else None} 2H {utc(sx["S2"]) if sx["S2"] else None} end {utc(sx["E2"])}; goals (wallclock, home, away, period): ' + '; '.join(f'{utc(w)[11:]} {h}-{a} p{p}' for w, h, a, p in sx['goals']) + f'\nESPN final regulation {g["reg"]}, 1H {g["h1"]}, header final {g["tl"]["hs"]}-{g["tl"]["as_"]}\n')
        else:
            ev = g['tl']['ev']; near = [e for e in ev if abs(e[0] - r.t_sig) < 90 or (e[3] + e[4] > (mk.get('line') or 0) and e[0] <= r.t_sig)][:4]
            f.write(f'ESPN plays near signal (wc, period, clock, home, away): {[(utc(e[0])[11:], e[1], e[2], e[3], e[4]) for e in near]} ; ESPN final {g["tl"]["hs"]}-{g["tl"]["as_"]}\n')
        f.write(f'signal t = {utc(r.t_sig)} (kick+{r.t_sig - g["kick"]:.0f}s), model p {r.p:.4f}, bought outcome index {r.side} ({json.loads(mk["outcomes"])[r.side]}), limit-fill print at {utc(r.t_fill)} px {r.px:.4f} (cost with 0.5c slip {r.cost:.4f}, fee {r.fee:.4f}/sh), {r.shares:.1f} shares\n')
        f.write('prints on our side (ts rel. signal, effective price, size) within -20..+40 s: ' + str([(int(tr['ts'][i] - r.t_sig), round(float(E[r.side][1][i]), 3), round(float(tr['size'][i]), 1)) for i in range(len(tr['ts'])) if E[r.side][0][i] and -20 <= tr['ts'][i] - r.t_sig <= 40][:14]) + '\n')
        f.write(f'result: win={r.win}; pnl/share = {r.win} - {r.cost:.4f} - {r.fee:.4f} = {r.pnl_sh:.4f}; $ = {r.shares * r.pnl_sh:.2f}; holding to closedTime {r.hold_min:.0f} min\n\n')
f.close(); print('hand check written')
