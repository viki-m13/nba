#!/usr/bin/env python3
"""DEV-only gate: per (kind, decision) pick the stacking variant with best 5-fold CV forecast gain over the market price; keep only if mean dLL>0 and
P(dLL<=0)<0.25 (cluster bootstrap).  Writes gate.json.  Never reads VAL/TEST."""
import json, sys, numpy as np, pandas as pd
import common as C, stack as ST
from dev_stack import cv
out = {}; log = []
for kind in ['moneyline', 'spreads', 'total']:
    p = pd.read_parquet(f'{C.R}/panel_{kind}.parquet'); p = p[(p.period == 'DEV') & p.price.between(0.05, 0.95)]
    out[kind] = {}
    for dec in ['T24h', 'T2h', 'T30m']:
        a = p[p.dec == dec]; best = None
        for v in (['S0', 'S1', 'S2', 'S3', 'S4'] if dec == 'T30m' else ['S0', 'S1', 'S2', 'S4']):   # DK-close variants only at T30m (closest to the close)
            try: d, q = cv(a, v, 0.5)
            except Exception: continue
            if len(d) < 150: continue
            diff = C.ll(d.price.values, d.yes_final.values) - C.ll(q, d.yes_final.values)
            m, lo, hi, pz = C.boot_diff(diff, d.event_slug.values)
            log.append(dict(kind=kind, dec=dec, variant=v, n=len(d), dLL=m, lo=lo, hi=hi, p_le0=pz))
            if best is None or m > best[0]: best = (m, v, pz, len(d))
        if best and best[0] > 0 and best[2] < 0.25: out[kind][dec] = dict(variant=best[1], C=0.5, dLL=best[0], p_le0=best[2], n=best[3])
pd.DataFrame(log).to_csv('/home/user/nba/results/predict/dev_gate_log.csv', index=False)
json.dump(out, open('/home/user/nba/src/predict/gate.json', 'w'), indent=1)
print(json.dumps(out, indent=1))
