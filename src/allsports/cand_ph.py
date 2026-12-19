#!/usr/bin/env python3
"""Add markets that only have PHANTOM (VAR-overturned goal) lock signals to cand_<lg>.json (then run fetch_fills.py <lg> to fetch them)."""
import sys, os, json; sys.path.insert(0, os.path.dirname(__file__))
from load import *; from signals import *
allg = load(list(SOCCER))
for g in allg: soccer_pre(g)
for lg in SOCCER:
    f = f'{D}/cand_{lg}.json'; df_ = f'{D}/fills/{lg}.done'
    if not os.path.exists(f): continue
    done = set(open(df_).read().split()); c = [x for x in json.load(open(f)) if x['cond'] in done]; json.dump(c, open(f, 'w'))   # restore original (fetched) list
    have = {x['cond']: x for x in c}; out = []
    for g in allg:
        if g['league'] != lg: continue
        for mk in g['markets']:
            if (mk['volumeNum'] or 0) < 3000: continue
            s = phantom_sigs(g, mk, 22)
            if not s: continue
            t0 = min(x[0] for x in s)
            if mk['conditionId'] not in have or t0 < have[mk['conditionId']]['tmin'] - 20:
                out.append(dict(cond=mk['conditionId'], tmin=t0, tmax=g['kick'] + 7 * 3600, game=g['key']))
    json.dump(out, open(f'{D}/cand_{lg}_ph.json', 'w')); print(lg, len(out), flush=True)
