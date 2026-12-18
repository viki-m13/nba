#!/usr/bin/env python3
"""Capacity curve: re-run the frozen DEV-gated strategies with per-market caps $10/25/50/100/250 (per-game cap = 2x) on VAL and TEST; ROI per $ vs size."""
import json, sys, numpy as np, pandas as pd
sys.argv = [sys.argv[0]] + [a for a in sys.argv[1:]]
import common as C, stack as ST, runner as RN, final_run_helpers as H
out = []
for kind, decs in GATE.items() if (GATE := H.GATE) else []:
    if not decs: continue
    P = H.panel(kind); ix = H.load_ix(kind)
    for dec, g in decs.items():
        for per in ['VAL', 'TEST']:
            train = P[(P.dec == dec) & (P.period.isin(['DEV'] if per == 'VAL' else ['DEV', 'VAL']))]
            m = ST.fit_offset(train, g['variant'], g['C']); a = P[(P.period == per) & (P.dec == dec)]; a = a.assign(q=ST.predict(m, a))
            for mode in ['taker', 'maker']:
                for cap in [10, 25, 50, 100, 250]:
                    RN.CAP_MKT = float(cap); RN.CAP_GAME = float(2 * cap)
                    tt = RN.simulate(a, ix, 'q', mode); s = RN.summarize(tt)
                    out.append(dict(kind=kind, dec=dec, period=per, mode=mode, cap_mkt=cap, **{k: s.get(k) for k in ['n', 'pnl', 'cost', 'roi', 'pnl_per_share']}))
df = pd.DataFrame(out); df.to_csv('/home/user/nba/results/predict/capacity.csv', index=False); print(df.round(4).to_string())
