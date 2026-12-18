import json, numpy as np, pandas as pd
from scipy.stats import norm
R = '/home/user/nbadata/predict'
SC = json.load(open(f'{R}/sched_coefs.json'))
def sched_adj(g):
    """schedule-adjusted expected margin (home) and total, using coefficients fit on pre-DEV games"""
    X = np.c_[np.ones(len(g)), (g.h_rest.clip(0, 4) - g.a_rest.clip(0, 4)), g.h_b2b - g.a_b2b, g.h_g4 - g.a_g4, g.h_tz.abs() - g.a_tz.abs(),
              (g.h_dist - g.a_dist) / 1000, g.alt.clip(lower=0) / 1000]
    m = g.pre_margin.values + X @ np.array(SC['coef'])
    Xt = np.c_[np.ones(len(g)), g.h_b2b + g.a_b2b, g.h_rest.clip(0, 4) + g.a_rest.clip(0, 4), (g.alt.abs() > 1000).astype(int)]
    t = g.exp_total.values + Xt @ np.array(SC['tcoef'])
    return m, t
def ll(p, y):
    p = np.clip(p, 1e-4, 1 - 1e-4); return -(y * np.log(p) + (1 - y) * np.log(1 - p))
def boot_diff(d, cl, n=2000, seed=0):
    """cluster bootstrap of mean(d) by cluster labels; returns mean, lo, hi, P(mean<=0)"""
    rng = np.random.default_rng(seed); u, inv = np.unique(cl, return_inverse=True)
    s = np.bincount(inv, d); c = np.bincount(inv)
    idx = rng.integers(0, len(u), (n, len(u))); m = s[idx].sum(1) / c[idx].sum(1)
    return d.mean(), np.percentile(m, 2.5), np.percentile(m, 97.5), (m <= 0).mean()


def load_trades(grp):
    """all shards of a trade group; a market appearing in two shards (forward + reverse fetchers) is taken from the first shard only"""
    import glob, os
    fs = sorted(glob.glob(f'{R}/trades/{grp}/*s_*.parquet')); seen = set(); out = []
    for f in fs:
        d = pd.read_parquet(f); ids = set(d.market_id.unique())
        d = d[~d.market_id.isin(seen)]; seen |= ids; out.append(d)
    return pd.concat(out, ignore_index=True) if out else None
