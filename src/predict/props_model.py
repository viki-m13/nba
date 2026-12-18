#!/usr/bin/env python3
"""Player-prop model: minutes x per-minute-rate (recency weighted, shrunk) + game-environment (pace/total, blowout, rest) -> NegBin.
Point-in-time: only box rows with tip < game tip.  Hyper-params fit on games before 2025-10-01 (2024-25 season) only; see fit_props().
usage: python3 props_model.py fit | features"""
import json, re, sys, unicodedata
import numpy as np, pandas as pd
from scipy.stats import nbinom
R = '/home/user/nbadata/predict'
STATS = {'points': 'pts', 'rebounds': 'reb', 'assists': 'ast'}
HPF = f'{R}/props_hp.json'
HP = dict(hl=10, n_max=30, k0=250.0, theta=dict(points=8.0, rebounds=6.0, assists=5.0), min_hl=8)
if sys.argv[1:2] != ['fit']:
    try: HP.update(json.load(open(HPF)))
    except Exception: pass


def norm(s):
    s = unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode().lower()
    s = re.sub(r"[.'\-]", '', s); s = re.sub(r'\b(jr|sr|ii|iii|iv)\b', '', s); return re.sub(r'\s+', ' ', s).strip()


def load_box():
    b = pd.read_parquet(f'{R}/box.parquet'); b['nm'] = b.name.map(norm)
    b = b[~b.dnp.astype(bool) & (b.minutes > 0)].sort_values('tip')
    idx = {}
    for a, d in b.groupby('athlete_id'):
        idx[a] = d
    byname = {}
    for a, d in b.groupby('nm'):
        byname[a] = sorted(set(d.athlete_id))
    return b, idx, byname


def player_feat(d, tip, stat, hp=HP):
    """d: athlete rows sorted by tip. returns dict or None"""
    k = np.searchsorted(d.tip.values, tip, 'left')
    if k < 5: return None
    h = d.iloc[max(0, k - hp['n_max']):k]
    n = len(h); w = 0.5 ** (np.arange(n)[::-1] / hp['hl']); wm = 0.5 ** (np.arange(n)[::-1] / hp['min_hl'])
    mins = h.minutes.values; st = h[STATS[stat]].values
    m_hat = (wm * mins).sum() / wm.sum()
    rate = (w * st).sum() / (w * mins).sum()
    prior = dict(pts=0.45, reb=0.17, ast=0.11)[STATS[stat]]
    sw = (w * mins).sum() / w.sum() * min(n, 15)   # approx effective minutes
    rate = (rate * sw + prior * hp['k0']) / (sw + hp['k0'])
    last = d.tip.values[k - 1]
    return dict(n=n, m_hat=m_hat, rate=rate, mu0=m_hat * rate, rest_days=(tip - last) / 86400, start_frac=h.starter.tail(5).mean(), team_id=int(h.team_id.iloc[-1]),
                m_sd=float(mins.std()))


def q_over(mu, line, theta):
    r = theta; p = r / (r + mu)
    return 1 - nbinom.cdf(np.floor(line), r, p)   # P(X > line) = P(X >= ceil(line)) for x.5 lines


if __name__ == '__main__' and sys.argv[1:2] == ['fit']:
    # fit theta + calibration on 2024-25 games (point-in-time features), pre-DEV only
    b, idx, byname = load_box(); cut = pd.Timestamp('2025-10-01', tz='UTC').timestamp()
    out = {}
    rows = {s: [] for s in STATS}
    for a, d in idx.items():
        d = d.reset_index(drop=True)
        for j in range(8, len(d)):
            if d.tip.iloc[j] >= cut: break
            for s in STATS:
                f = player_feat(d.iloc[:j + 1], d.tip.iloc[j] , s)  # tip < tip_j excludes game j itself
                if f: rows[s].append((f['mu0'], d[STATS[s]].iloc[j], f['n']))
    hp = dict(HP); hp['theta'] = {}
    for s, r in rows.items():
        a = np.array(r); mu, y = a[:, 0], a[:, 1]
        best = None
        for th in [2, 3, 4, 6, 8, 12, 20, 40]:
            for sc in [0.95, 1.0, 1.05]:
                p = th / (th + mu * sc); ll = nbinom.logpmf(y, th, p).mean()
                if best is None or ll > best[0]: best = (ll, th, sc)
        hp['theta'][s] = best[1]; print(s, len(a), best, 'mean y/mu', (y.mean() / mu.mean()).round(3))
    json.dump(hp, open(HPF, 'w'))
