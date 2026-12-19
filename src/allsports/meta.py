#!/usr/bin/env python3
"""game metadata (split, day) + settlement agreement + VAR stats -> D/gamemeta.json, R/settlement_agreement.csv, R/var_stats.csv"""
import sys, os, json, collections, datetime as dt
import pandas as pd
sys.path.insert(0, os.path.dirname(__file__))
from load import *
games = load()
for g in games:
    if g['league'] in SOCCER: soccer_pre(g)
meta = [dict(league=g['league'], sport=sport_of(g['league']), game=g['key'], split=g['split'], day=dt.datetime.fromtimestamp(g['kick'], dt.UTC).strftime('%Y-%m-%d')) for g in games]
json.dump(meta, open(f'{D}/gamemeta.json', 'w'))
def strat(g, mk):
    ty = mk['sportsMarketType']
    return {'totals': 'totals', 'first_half_totals': '1h_totals', 'both_teams_to_score': 'btts', 'moneyline': 'moneyline', 'spreads': 'spreads'}.get(ty)
c = collections.defaultdict(lambda: [0, 0, 0])
for g in games:
    for mk in g['markets']:
        st = strat(g, mk)
        if not st or (mk['volumeNum'] or 0) < 3000: continue
        k = (g['league'], sport_of(g['league']), st); c[k][2] += 1
        t = truth(g, mk); w = winner(mk)
        if t is None or w is None: continue
        c[k][0] += 1; c[k][1] += int(t == w)
pd.DataFrame([dict(league=k[0], sport=k[1], mtype=k[2], n_markets=v[2], n=v[0], n_agree=v[1], agree=v[1] / v[0] if v[0] else None) for k, v in sorted(c.items())]).to_csv(f'{R}/settlement_agreement_raw.csv', index=False)
# per-stratum agreement (maps market type -> strata)
M2S = {'totals': ['over_lock', 'under_near'], '1h_totals': ['1h_over_lock', '1h_under_lock'], 'btts': ['btts_lock'], 'moneyline': ['ml_near'], 'spreads': ['spread_near']}
rows = []
for k, v in c.items():
    for s in M2S[k[2]]: rows.append(dict(league=k[0], sport=k[1], stratum=s, n=v[0], n_agree=v[1]))
pd.DataFrame(rows).to_csv(f'{R}/settlement_agreement.csv', index=False)
# VAR / disallowed-goal mentions (soccer commentary)
vs = collections.defaultdict(lambda: dict(games=0, goals=0, games_var=0, mentions=0, disallow=0))
for g in games:
    if g['league'] not in SOCCER: continue
    v = vs[g['league']]; v['games'] += 1; v['goals'] += sum(g['reg']); vv = g['tl']['var']; v['mentions'] += len(vv)
    v['games_var'] += int(len(vv) > 0); v['disallow'] += sum(1 for x in vv if re.search(r'disallow|overturn|no goal|cancel', x[1], re.I))
pd.DataFrame([dict(league=k, **v) for k, v in vs.items()]).to_csv(f'{R}/var_stats.csv', index=False)
print('meta done')
