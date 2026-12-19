#!/usr/bin/env python3
"""Candidate markets (any config at pmin .99/mult 1.0, d 22 s) per league -> D/cand_<lg>.json: [{cond, tmin, game}]"""
import sys, json, os; sys.path.insert(0, os.path.dirname(__file__))
from load import *; from signals import *
lgs = sys.argv[1:]
VOLMIN = 3000
allg = load(); 
for g in allg:
    if g['league'] in SOCCER: soccer_pre(g)
M = Models(); M.fit(allg)
for lg in lgs:
    c = []
    for g in allg:
        if g['league'] != lg: continue
        for mk in g['markets']:
            if mk['sportsMarketType'] not in ('totals', 'first_half_totals', 'both_teams_to_score', 'moneyline', 'spreads') or (mk['volumeNum'] or 0) < VOLMIN: continue
            s = gen(M, g, mk, dict(pmin=0.99, mult=1.0), 22)
            if s: c.append(dict(cond=mk['conditionId'], tmin=min(x[0] for x in s), tmax=g['kick'] + 7 * 3600, game=g['key']))
    json.dump(c, open(f'{D}/cand_{lg}.json', 'w')); print(lg, len(c), flush=True)
