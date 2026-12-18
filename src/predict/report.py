#!/usr/bin/env python3
"""Aggregation only (no new configs): per-period tables, pooled bootstrap, deflated Sharpe, monthly accounts, plots, hand check.  Reads results/predict/*.csv*"""
import glob, json, sys
import numpy as np, pandas as pd
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
from scipy.stats import norm, skew, kurtosis
import common as C
O = '/home/user/nba/results/predict'; R = C.R
tr = pd.concat([pd.read_csv(f'{O}/trades_core.csv.gz'), pd.read_csv(f'{O}/trades_ideas.csv.gz')], ignore_index=True)
tr['key'] = tr.kind.astype(str) + '|' + tr.dec.astype(str) + '|' + tr['mode'].astype(str)
tr['is_null'] = tr.strategy.str.startswith('null_'); tr['base'] = np.where(tr.is_null, tr.strategy, 'strategy')
tr['sl'] = np.where(tr.game_date >= '2026-12-12', 'NEW', '')
BANK = 10_000.0


def stats(d):
    if len(d) == 0: return {}
    day = d.groupby('game_date').pnl.sum() / BANK; eq = (1 + day).cumprod()
    mon = d.assign(m=d.game_date.str[:7]).groupby('m').pnl.sum() / BANK
    dd = (eq / eq.cummax() - 1).min()
    return dict(n=len(d), games=d.event_slug.nunique(), win=d.won.mean(), cost=d.cost.sum(), pnl=d.pnl.sum(), roi_per_dollar=d.pnl.sum() / d.cost.sum(), cents_per_share=100 * d.pnl.sum() / d.shares.sum(),
                sharpe=(day.mean() / day.std() * np.sqrt(200)) if len(day) > 5 and day.std() > 0 else np.nan, ret_on_10k=d.pnl.sum() / BANK, max_dd=dd, worst_month=mon.min(), months=len(mon),
                trades_per_day=len(d) / d.game_date.nunique())


rows = []
for (key, base), a in tr.groupby(['key', 'base']):
    for per in ['VAL', 'TEST', 'NEW']:
        d = a[a.period == 'TEST'] if per == 'NEW' else a[a.period == per]
        if per == 'NEW': d = d[d.game_date >= '2026-12-12']
        s = stats(d)
        if s: rows.append(dict(key=key, series=base, period=per, **s))
S = pd.DataFrame(rows); S.to_csv(f'{O}/per_period_table.csv', index=False)


def boot(d, n=3000, seed=0):
    g = d.groupby('event_slug').pnl.agg(['sum', 'size']); rng = np.random.default_rng(seed); idx = rng.integers(0, len(g), (n, len(g)))
    m = g['sum'].values[idx].sum(1) / g['size'].values[idx].sum(1); return d.pnl.mean(), np.percentile(m, 2.5), np.percentile(m, 97.5), (m <= 0).mean()


def dsr(day, N=60):
    day = day.dropna(); T = len(day)
    if T < 10 or day.std() == 0: return np.nan
    sr = day.mean() / day.std(); g3, g4 = skew(day), kurtosis(day, fisher=False)
    sd = np.sqrt((1 - g3 * sr + (g4 - 1) / 4 * sr ** 2) / (T - 1)); em = 0.5772
    sr0 = sd * ((1 - em) * norm.ppf(1 - 1 / N) + em * norm.ppf(1 - 1 / (N * np.e)))
    return norm.cdf((sr - sr0) / sd)


pool = []
for (key), a in tr[~tr.is_null].groupby('key'):
    d = a[a.period.isin(['VAL', 'TEST'])]
    if len(d) < 30: continue
    m, lo, hi, p = boot(d); day = d.groupby('game_date').pnl.sum() / BANK
    nulls = tr[tr.is_null & (tr.key == key) & tr.period.isin(['VAL', 'TEST'])]
    nr = {n: (x.pnl.sum() / x.cost.sum() if len(x) else np.nan) for n, x in nulls.groupby('strategy')}
    per = {p_: (d[d.period == p_].pnl.sum() / d[d.period == p_].cost.sum() if (d.period == p_).any() else np.nan) for p_ in ['VAL', 'TEST']}
    pool.append(dict(key=key, n=len(d), mean_pnl_per_trade=m, ci_lo=lo, ci_hi=hi, p_mean_le0=p, roi_val=per['VAL'], roi_test=per['TEST'], dsr=dsr(day), **{f'roi_{k}': v for k, v in nr.items()}))
PL = pd.DataFrame(pool); PL.to_csv(f'{O}/pooled_bootstrap.csv', index=False)
# monthly fresh accounts
mon = tr[~tr.is_null].assign(m=lambda d: d.game_date.str[:7]).groupby(['key', 'period', 'm']).agg(pnl=('pnl', 'sum'), cost=('cost', 'sum'), n=('pnl', 'size')).reset_index()
mon['ret_on_10k'] = mon.pnl / BANK; mon.to_csv(f'{O}/monthly_accounts.csv', index=False)
# equity plot
fig, ax = plt.subplots(figsize=(11, 6)); best = PL.sort_values('roi_val', ascending=False)
sel = list(PL.sort_values('n', ascending=False).key.head(6))
for k in sel:
    for base, ls in [('strategy', '-'), ('null_randside', ':'), ('null_fav', '--')]:
        d = tr[(tr.key == k) & (tr.base == base) & tr.period.isin(['VAL', 'TEST'])]
        if len(d) < 10: continue
        day = d.groupby('game_date').pnl.sum() / BANK; eq = (1 + day.sort_index()).cumprod()
        ax.plot(pd.to_datetime(eq.index), eq.values, ls, lw=1.6 if base == 'strategy' else 0.8, label=f'{k} {base}')
ax.set_yscale('log'); ax.axvline(pd.Timestamp('2026-10-21'), color='k', lw=0.8); ax.text(pd.Timestamp('2026-10-22'), ax.get_ylim()[0], 'TEST', va='bottom')
ax.set_title('Equity of \\$1 (fixed \\$10k-account sizing, VAL then TEST; dotted = random-side null, dashed = favourite null)'); ax.legend(fontsize=6, ncol=2); ax.set_ylabel('equity per \\$1')
plt.tight_layout(); plt.savefig(f'{O}/equity_per_dollar.png', dpi=130); plt.close()
print(S.round(4).to_string()); print(PL.round(4).to_string())
