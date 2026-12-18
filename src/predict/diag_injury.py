#!/usr/bin/env python3
"""Idea 2 diagnostic: does the Polymarket moneyline price (T30m) fully reflect publicly knowable absences (rotation players who missed the previous game)?
res = actual home margin - market-implied margin (sigma*Phi^-1(p_home)); slope on d_out (value of away absences minus home absences; our proxy).
Also reports our ratings-model adjustment beta*d_out and the slope in the ratings-model residual."""
import json, numpy as np, pandas as pd
from scipy.stats import norm
import common as C
R = C.R; SIG = C.SC['sig_margin']
P = pd.read_parquet(f'{R}/panel_moneyline.parquet'); g = pd.read_parquet(f'{R}/gt.parquet')
av = pd.read_parquet(f'{R}/avail.parquet')[['espn_id', 'd_out']]; av['espn_id'] = av.espn_id.astype(str)
P = P[(P.dec == 'T30m') & P.price.between(0.05, 0.95)].merge(av, left_on=P.espn_id.astype(str), right_on='espn_id', how='left', suffixes=('', '_a')) if False else P[(P.dec == 'T30m') & P.price.between(0.05, 0.95)].assign(espn_id=lambda d: d.espn_id.astype(str)).merge(av, on='espn_id', how='left')
P['mkt_margin'] = SIG * norm.ppf(1 - P.price)    # price = P(away wins) -> home margin
P['res'] = P.margin - P.mkt_margin
import sys
ALLOWED = sys.argv[1].split(',') if len(sys.argv) > 1 else ['DEV']
rows = []
for per, d in P.groupby('period'):
    if per not in ALLOWED: continue
    d = d[d.d_out.notna() & (d.d_out.abs() > 0)] if False else d[d.d_out.notna()]
    if len(d) < 50: continue
    x = d.d_out.values; y = d.res.values; b = (x * y).sum() / (x * x).sum(); n = len(d)
    se = np.sqrt(((y - b * x) ** 2).sum() / (n - 1) / (x * x).sum())
    big = d[d.d_out.abs() >= 8]
    rows.append(dict(period=per, n=n, slope_pts_per_unit=b, se=se, t=b / se, sd_dout=x.std(), n_big=len(big), big_mean_res_signed=(big.res * np.sign(big.d_out)).mean() if len(big) else np.nan,
                     model_beta=json.load(open(f'{R}/avail_coef.json'))['beta']))
out = pd.DataFrame(rows); print(out.round(3).to_string()); out.to_csv('/home/user/nba/results/predict/diag_injury_absences.csv', index=False)
