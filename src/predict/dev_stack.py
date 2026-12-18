#!/usr/bin/env python3
"""DEV-only: 5-fold (by game) CV of stacking variants vs market price, per kind x decision time. refuses VAL/TEST."""
import sys, numpy as np, pandas as pd
import common as C, stack as ST
def cv(d, variant, C_=0.5, k=5):
    d = d.dropna(subset=ST.VARIANTS[variant] + ['price', 'yes_final']).reset_index(drop=True)
    games = d.event_slug.unique(); rng = np.random.default_rng(1); fold = dict(zip(games, rng.integers(0, k, len(games))))
    f = d.event_slug.map(fold).values; q = np.full(len(d), np.nan)
    for i in range(k):
        m = ST.fit_offset(d[f != i], variant, C_); q[f == i] = ST.predict(m, d[f == i])
    return d, q
def run(kind):
    p = pd.read_parquet(f'{C.R}/panel_{kind}.parquet'); p = p[(p.period == 'DEV') & p.price.between(0.05, 0.95)]
    for dec in ['T24h', 'T2h', 'T30m']:
        a = p[p.dec == dec]
        for variant in ['S0', 'S1', 'S2', 'S3', 'S4']:
            for C_ in [0.1, 1.0]:
                try: d, q = cv(a, variant, C_)
                except Exception as e: continue
                if len(d) < 80: continue
                y = d.yes_final.values; diff = C.ll(d.price.values, y) - C.ll(q, y)
                m, lo, hi, pz = C.boot_diff(diff, d.event_slug.values)
                print(f'{kind:9s} {dec:4s} {variant} C={C_:<4} n={len(d):5d} dLL(mkt-stack)={m:+.5f} [{lo:+.5f},{hi:+.5f}] P(<=0)={pz:.3f}')
if __name__ == '__main__':
    for k in sys.argv[1:]: run(k)
