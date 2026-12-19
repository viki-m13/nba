#!/usr/bin/env python3
"""Capacity, compounding projection and equity chart for the strata that PASS at d=35 (or, with --all, every stratum with a chosen config, flagged)."""
import sys, os, json, heapq
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(__file__))
from common import *
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
ALL = '--all' in sys.argv; CAP_GAME = 3
S = pd.read_csv(f'{R}/strata_summary.csv'); T = pd.read_csv(f'{R}/trades_selected_d35.csv')
gm = pd.DataFrame(json.load(open(f'{D}/gamemeta.json')))
use = S[(S.PASS_d35 == True) | ALL][['sport', 'stratum']].drop_duplicates() if len(S) else S
keys = set(map(tuple, use.values)); tag = 'all' if ALL else 'pass'
T = T[[(a, b) in keys for a, b in zip(T.sport, T.stratum)]].copy()
if len(T):
    T = T.sort_values('t_fill'); T['rank'] = T.groupby('game').cumcount(); Tc = T[T['rank'] < CAP_GAME].copy()
else: Tc = T
days_all = gm[gm.split.isin(['VAL', 'TEST']) & gm.sport.isin(set(T.sport))].day.nunique() if len(T) else 0
rows = []
for sp in sorted(set(T.sport)) if len(T) else []:
    x = Tc[Tc.sport == sp]; dsp = gm[gm.split.isin(['VAL', 'TEST']) & (gm.sport == sp)].day.nunique()
    rows.append(dict(sport=sp, trades=len(x), game_days=dsp, trades_day=len(x) / dsp, win=x.win.mean(), cps=100 * x.pnl_sh.mean(), usd=(x.shares * x.pnl_sh).sum(), usd_day=(x.shares * x.pnl_sh).sum() / dsp,
                     uncapped_trades=len(T[T.sport == sp]), hold_med_min=x.hold_min.median(), avg_usd_per_trade=(x.shares * x.cost).mean()))
if len(T):
    rows.append(dict(sport='ALL', trades=len(Tc), game_days=days_all, trades_day=len(Tc) / days_all, win=Tc.win.mean(), cps=100 * Tc.pnl_sh.mean(), usd=(Tc.shares * Tc.pnl_sh).sum(),
                     usd_day=(Tc.shares * Tc.pnl_sh).sum() / days_all, uncapped_trades=len(T), hold_med_min=Tc.hold_min.median(), avg_usd_per_trade=(Tc.shares * Tc.cost).mean()))
pd.DataFrame(rows).to_csv(f'{R}/portfolio_{tag}.csv', index=False); print(pd.DataFrame(rows).round(3).to_string())
# ---- compounding with conservative win rate (actual - 1pp), time-ordered, capital locked until settlement
wr = Tc.groupby(['sport', 'stratum']).win.mean().to_dict() if len(Tc) else {}
def compound(B0, f):
    eq = B0; cash = B0; heap = []; curve = []; nt = 0
    for r in Tc.sort_values('t_fill').itertuples():
        while heap and heap[0][0] <= r.t_fill: _, back = heapq.heappop(heap); cash += back
        tot = cash + sum(h[1] for h in heap)
        stake = min(f * tot, r.avail * r.cost, cash)
        if stake < 1.0 or stake / r.cost < 5: continue
        shares = stake / r.cost; pc = max(wr[(r.sport, r.stratum)] - 0.01, 0.0)
        pnl = shares * (pc - r.cost - r.fee); cash -= stake; nt += 1
        heapq.heappush(heap, (r.t_fill + r.hold_min * 60, stake + pnl)); curve.append((r.t_fill, tot + pnl))
    while heap: _, back = heapq.heappop(heap); cash += back
    return cash, nt, curve
out = []
if len(Tc):
    span = (Tc.t_fill.max() - Tc.t_fill.min()) / 86400.0
    for B0 in (1000, 10000):
        for f in (0.10, 0.25):
            end, nt, _ = compound(B0, f); out.append(dict(start=B0, frac=f, end=end, mult=end / B0, trades=nt, calendar_days=span, game_days=days_all, daily_growth_pct_per_game_day=100 * ((end / B0) ** (1 / max(days_all, 1)) - 1)))
pd.DataFrame(out).to_csv(f'{R}/compound_{tag}.csv', index=False); print(pd.DataFrame(out).round(3).to_string())
# ---- chart (use \$ escapes)
fig, ax = plt.subplots(1, 2, figsize=(13, 4.5))
if len(Tc):
    for sp, x in Tc.groupby('sport'):
        x = x.sort_values('t_fill'); ax[0].plot(pd.to_datetime(x.t_fill, unit='s'), (x.shares * x.pnl_sh).cumsum(), label=sp)
    ax[0].legend(); ax[0].set_title(f'Cumulative P&L at \\${50} cap per trade ({tag}, per-game cap {CAP_GAME}) VAL+TEST'); ax[0].set_ylabel('\\$ cumulative'); ax[0].tick_params(axis='x', rotation=30)
    _, _, c1 = compound(1000, 0.10); _, _, c2 = compound(10000, 0.10)
    if c1: ax[1].plot(pd.to_datetime([a for a, b in c1], unit='s'), [b for a, b in c1], label='start \\$1k, 10% per trade')
    if c2: ax[1].plot(pd.to_datetime([a for a, b in c2], unit='s'), [b / 10 for a, b in c2], label='start \\$10k (shown /10)')
    ax[1].set_yscale('log'); ax[1].set_title('Compounding at (actual win rate - 1pp)'); ax[1].legend(); ax[1].tick_params(axis='x', rotation=30)
else:
    ax[0].text(0.5, 0.5, 'no stratum passed the pre-registered bar', ha='center'); ax[1].axis('off')
plt.tight_layout(); plt.savefig(f'{R}/EQUITY_{tag}.png', dpi=110); print('chart ok')
