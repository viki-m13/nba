#!/usr/bin/env python3
"""Fit frozen hyper-parameters using ONLY games tipping before 2025-10-01 (pre-DEV). Writes hparams.json and sched_coefs.json."""
import json, itertools, numpy as np, pandas as pd
import ratings as R
CUT = int(pd.Timestamp('2025-10-01', tz='UTC').timestamp())
g = R.load_games(); g = g[g.tip < CUT].reset_index(drop=True)
best = None
for k, carry, hca, tk in itertools.product([0.015, 0.02, 0.025, 0.03, 0.04], [0.3, 0.4, 0.5, 0.6], [1.5, 2.0, 2.5], [0.02]):
    hp = dict(k=k, carry=carry, hca=hca, tk=tk, tcarry=0.5)
    f = R.run(hp, g); f = f[f.season >= 2022]   # score on 2021-22+ (rating burn-in 2019-21)
    mse = ((f.margin - f.pre_margin) ** 2).mean(); tm = ((f.total - f.exp_total) ** 2).mean()
    sc = mse + 0.0 * tm
    if best is None or sc < best[0]: best = (sc, hp, mse, tm)
print('best', best)
hp = best[1]
# totals decay fit separate
bt = None
for tk in [0.01, 0.02, 0.03, 0.05]:
    h2 = dict(hp, tk=tk); f = R.run(h2, g); f = f[f.season >= 2022]; tm = ((f.total - f.exp_total) ** 2).mean()
    if bt is None or tm < bt[0]: bt = (tm, tk)
hp['tk'] = bt[1]; print('tk', bt)
json.dump(hp, open('/home/user/nbadata/predict/hparams.json', 'w'))
f = R.run(hp, g); f = f[(f.season >= 2022) & (f.n_h >= 5) & (f.n_a >= 5)]
X = pd.DataFrame(dict(rest_d=(f.h_rest.clip(0, 4) - f.a_rest.clip(0, 4)), b2b_d=f.h_b2b - f.a_b2b, g4_d=f.h_g4 - f.a_g4,
                      tz_d=f.h_tz.abs() - f.a_tz.abs(), dist_d=(f.h_dist - f.a_dist) / 1000, alt=f.alt.clip(lower=0) / 1000))
resid = f.margin - f.pre_margin
A = np.c_[np.ones(len(X)), X.values]; coef, *_ = np.linalg.lstsq(A, resid.values, rcond=None)
res2 = resid - A @ coef
print('sched coefs', dict(zip(['const'] + list(X.columns), coef.round(3))), 'resid sd', res2.std(), 'before', resid.std())
# totals schedule effects
Xt = pd.DataFrame(dict(b2b=f.h_b2b + f.a_b2b, rest=(f.h_rest.clip(0, 4) + f.a_rest.clip(0, 4)), alt=(f.alt.abs() > 1000).astype(int)))
rt = f.total - f.exp_total; At = np.c_[np.ones(len(Xt)), Xt.values]; ct, *_ = np.linalg.lstsq(At, rt.values, rcond=None)
print('total coefs', ct.round(3), 'sd', (rt - At @ ct).std())
json.dump(dict(cols=list(X.columns), coef=coef.tolist(), sig_margin=float(res2.std()), tcols=list(Xt.columns), tcoef=ct.tolist(),
               sig_total=float((rt - At @ ct).std())), open('/home/user/nbadata/predict/sched_coefs.json', 'w'))
