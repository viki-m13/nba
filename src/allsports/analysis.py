#!/usr/bin/env python3
"""Selection on DEV, evaluation on VAL/TEST, placebos, capacity, projection, CSVs. usage: analysis.py [--dev-only]"""
import sys, os, json, glob, math, collections
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(__file__))
from common import *
DEVONLY = '--dev-only' in sys.argv
OUT = R; os.makedirs(OUT, exist_ok=True)
def rd(d, s):
    f = f'{D}/sim_d{d}_s{s}.parquet'; return pd.read_parquet(f) if os.path.exists(f) else None
def boot_p(df, B=2000, seed=0):
    """game-clustered bootstrap: P(mean pnl/share <= 0)."""
    if len(df) == 0: return np.nan, np.nan
    g = df.groupby('game').agg(s=('pnl_sh', 'sum'), n=('pnl_sh', 'size')); rng = np.random.default_rng(seed); k = len(g)
    s, n = g.s.values, g.n.values; ms = []
    for _ in range(B):
        i = rng.integers(0, k, k); ms.append(s[i].sum() / max(n[i].sum(), 1))
    ms = np.array(ms); return float((ms <= 0).mean()), float(np.percentile(ms, 2.5))
def tstat(df):
    if len(df) < 3: return np.nan
    g = df.groupby('game').pnl_sh.agg(['sum', 'size']); m = g['sum'].sum() / g['size'].sum()
    r = (g['sum'] - m * g['size']); se = math.sqrt((r ** 2).sum()) / g['size'].sum(); return m / se if se > 0 else np.nan
def summ(df, days=None):
    if len(df) == 0: return dict(n=0, win=np.nan, cps=np.nan, usd=0.0, per_day=np.nan, usd_day=np.nan, be=np.nan, hold_med=np.nan)
    usd = float((df.shares * df.pnl_sh).sum())
    return dict(n=len(df), win=df.win.mean(), cps=100 * df.pnl_sh.mean(), usd=usd, per_day=len(df) / days if days else np.nan, usd_day=usd / days if days else np.nan,
                be=(df.cost + df.fee).mean(), hold_med=df.hold_min.median())
def choose(dev):
    """per (sport, stratum): config with best DEV mean pnl/share among those with n>=20."""
    ch = {}
    for (sp, st), x in dev.groupby(['sport', 'stratum']):
        best = None
        for (e, m), y in x.groupby(['edge', 'mult']):
            if len(y) < 20: continue
            v = y.pnl_sh.mean()
            if best is None or v > best[0]: best = (v, e, m, len(y))
        ch[(sp, st)] = best
    return ch
def pick(df, sp, st, e, m): return df[(df.sport == sp) & (df.stratum == st) & (df.edge == e) & (df.mult == m)]
def split_days(gm, sport, spl):
    x = gm[(gm.sport == sport) & gm.split.isin(spl)]; return max(x.day.nunique(), 1)
if __name__ == '__main__':
    base = rd(35, 0)
    gm = pd.DataFrame(json.load(open(f'{D}/gamemeta.json')))  # league, sport, game, split, day (built by meta.py)
    ch = choose(base[base.split == 'DEV'])
    agree = pd.read_csv(f'{OUT}/settlement_agreement.csv')
    rows = []; sel_tr = []
    SPL = ['DEV'] if DEVONLY else ['VAL', 'TEST']
    for (sp, st), best in sorted(ch.items()):
        if best is None: rows.append(dict(sport=sp, stratum=st, note='no config with >=20 DEV trades')); continue
        _, e, m, ndev = best; r = dict(sport=sp, stratum=st, edge=e, mult=m, n_dev=ndev, dev_cps=100 * best[0])
        ag = agree[(agree.sport == sp) & (agree.stratum == st)]; r['agree'] = (ag.n_agree.sum() / ag.n.sum()) if len(ag) and ag.n.sum() else np.nan
        for d in (35, 22, 60, 90, 120):
            dd = rd(d, 0)
            if dd is None: continue
            x = pick(dd, sp, st, e, m)
            for spl in (['DEV'] if DEVONLY else ['VAL', 'TEST']):
                y = x[x.split == spl]; r[f'd{d}_{spl}_n'] = len(y); r[f'd{d}_{spl}_cps'] = 100 * y.pnl_sh.mean() if len(y) else np.nan
            if not DEVONLY:
                y = x[x.split.isin(['VAL', 'TEST'])]; p, lo = boot_p(y); r[f'd{d}_vt_n'] = len(y); r[f'd{d}_vt_cps'] = 100 * y.pnl_sh.mean() if len(y) else np.nan
                r[f'd{d}_vt_P0'] = p; r[f'd{d}_vt_win'] = y.win.mean() if len(y) else np.nan; r[f'd{d}_vt_be'] = (y.cost + y.fee).mean() if len(y) else np.nan
                if d == 35:
                    r['t'] = tstat(y); r['ci_lo_cps'] = 100 * lo; sel_tr.append(y)
        l = rd(35, 120)
        if l is not None and not DEVONLY:
            y = pick(l, sp, st, e, m); y = y[y.split.isin(['VAL', 'TEST'])]; r['late120_n'] = len(y); r['late120_cps'] = 100 * y.pnl_sh.mean() if len(y) else np.nan
        rows.append(r)
    S = pd.DataFrame(rows)
    if not DEVONLY:
        def passes(r, d):
            try:
                return bool(r['d%d_VAL_cps' % d] > 0 and r['d%d_TEST_cps' % d] > 0 and r['d%d_vt_P0' % d] < 0.05 and r['d%d_vt_win' % d] >= r['d%d_vt_be' % d] + 0.01
                            and r['agree'] >= 0.99 and r['d%d_vt_n' % d] >= 30)
            except Exception: return False
        S['PASS_d35'] = S.apply(lambda r: passes(r, 35), axis=1); S['PASS_d90'] = S.apply(lambda r: passes(r, 90), axis=1); S['PASS_d22'] = S.apply(lambda r: passes(r, 22), axis=1)
    S.to_csv(f'{OUT}/strata_summary{"_dev" if DEVONLY else ""}.csv', index=False)
    pd.set_option('display.width', 250); pd.set_option('display.max_columns', 60)
    print(S.round(3).to_string())
    if DEVONLY: sys.exit()
    T = pd.concat(sel_tr) if sel_tr else pd.DataFrame(); T.to_csv(f'{OUT}/trades_selected_d35.csv', index=False)
    json.dump({f'{k[0]}|{k[1]}': v for k, v in ch.items() if v}, open(f'{OUT}/chosen_configs.json', 'w'), default=float)
