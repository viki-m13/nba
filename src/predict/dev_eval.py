#!/usr/bin/env python3
"""DEV-only forecast-skill report (refuses to touch VAL/TEST). usage: dev_eval.py kind [kind...]"""
import sys, numpy as np, pandas as pd
import common as C
R = C.R
def run(kind, per='DEV'):
    assert per == 'DEV'
    p = pd.read_parquet(f'{R}/panel_{kind}.parquet'); p = p[p.period == 'DEV']
    p = p[p.price.between(0.03, 0.97)]
    for mt, a in p.groupby('mtype'):
        for dec, d in a.groupby('dec'):
            d = d[d.q_model.notna()]
            if len(d) < 30: continue
            y = d.yes_final.values; lm = C.ll(d.price.values, y); lq = C.ll(d.q_model.values, y)
            m, lo, hi, pz = C.boot_diff(lm - lq, d.event_slug.values)
            s = f'{kind:9s} {mt:9s} {dec:4s} n={len(d):5d} games={d.event_slug.nunique():4d} LL mkt={lm.mean():.4f} model={lq.mean():.4f} (mkt-model={m:+.4f} [{lo:+.4f},{hi:+.4f}])'
            dd = d[d.q_dk.notna()]
            if len(dd) > 30:
                ld = C.ll(dd.q_dk.values, dd.yes_final.values); lmm = C.ll(dd.price.values, dd.yes_final.values)
                m2, lo2, hi2, _ = C.boot_diff(lmm - ld, dd.event_slug.values)
                s += f' | DK n={len(dd)} mkt={lmm.mean():.4f} dk={ld.mean():.4f} ({m2:+.4f} [{lo2:+.4f},{hi2:+.4f}])'
            print(s)
if __name__ == '__main__':
    for k in sys.argv[1:]: run(k)
