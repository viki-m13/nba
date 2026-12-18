#!/usr/bin/env python3
"""Null forecasts for moneyline (descriptive): constant home-win rate (train mean pre-DEV), simple Elo (pre_margin only), full ratings model, DK, vs the market, per period at T30m and T24h."""
import numpy as np, pandas as pd
from scipy.stats import norm
import common as C
R = C.R
P = pd.read_parquet(f'{R}/panel_moneyline.parquet'); gt = pd.read_parquet(f'{R}/gt.parquet').drop_duplicates('event_slug').set_index('event_slug')
tf = pd.read_parquet(f'{R}/team_features.parquet'); tf = tf[(tf.tip < 1759276800) & (tf.season >= 2021) & (tf.stype == 2)]; base = (tf.margin > 0).mean()
rows = []
for per in ['DEV', 'VAL', 'TEST']:
    for dec in ['T24h', 'T30m']:
        a = P[(P.period == per) & (P.dec == dec) & P.price.between(0.05, 0.95)].copy(); g = gt.reindex(a.event_slug)
        a['q_elo'] = 1 - norm.cdf(g.pre_margin.values / C.SC['sig_margin']); a['q_const'] = 1 - base
        y = a.yes_final.values; lm = C.ll(a.price.values, y)
        for src in ['q_const', 'q_elo', 'q_model', 'q_dk']:
            d = a[a[src].notna()]; yy = d.yes_final.values; l = C.ll(d[src].values, yy); lmm = C.ll(d.price.values, yy)
            m, lo, hi, p = C.boot_diff(lmm - l, d.event_slug.values)
            rows.append(dict(period=per, dec=dec, src=src, n=len(d), ll_mkt=lmm.mean(), ll_src=l.mean(), mkt_minus_src=m, lo=lo, hi=hi))
out = pd.DataFrame(rows); out.to_csv('/home/user/nba/results/predict/forecast_skill_moneyline_baselines.csv', index=False); print(out.round(4).to_string())
