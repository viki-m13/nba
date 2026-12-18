#!/usr/bin/env python3
import numpy as np, pandas as pd
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
import common as C
R = C.R; O = '/home/user/nba/results/predict'
fig, axs = plt.subplots(2, 3, figsize=(15, 8.5))
bins = np.array([0.05, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.95])
for j, (kind, dec) in enumerate([('moneyline', 'T30m'), ('spreads', 'T30m'), ('total', 'T30m')]):
    P = pd.read_parquet(f'{R}/panel_{kind}.parquet')
    for i, per in enumerate(['VAL', 'TEST']):
        ax = axs[i, j]; a = P[(P.period == per) & (P.dec == dec) & P.price.between(0.05, 0.95)]
        ax.plot([0, 1], [0, 1], 'k:', lw=0.8)
        for col, lab, st in [('price', 'Polymarket price', 'o-'), ('q_model', 'ratings model', 's--'), ('q_dk', 'DK close (timing caveat)', '^--')]:
            d = a[a[col].notna()]; b = pd.cut(d[col], bins); g = d.groupby(b, observed=True).agg(x=(col, 'mean'), y=('yes_final', 'mean'), n=('yes_final', 'size'))
            g = g[g.n >= 15]; ax.plot(g.x, g.y, st, label=f'{lab} (n={len(d)})', ms=4)
        ax.set_title(f'{kind} {dec} - {per}', fontsize=10); ax.set_xlabel('predicted P(YES)'); ax.set_ylabel('realised frequency'); ax.legend(fontsize=7)
plt.tight_layout(); plt.savefig(f'{O}/calibration.png', dpi=120)
