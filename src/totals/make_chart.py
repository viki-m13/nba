#!/usr/bin/env python3
"""Equity chart (walk-forward, d=22, slip 0.5c, conservative fee): fixed $50 cap per trade and compounding from $100."""
import json, numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
R = "/home/user/nba/results/totals"
eq = pd.read_csv(f"{R}/equity_d22.csv", index_col=0); J = json.load(open(f"{R}/results.json"))
S = pd.read_csv(f"{R}/summary_all.csv"); h = S[(S.kind == "WF") & (S.d == 22) & (S.slip == 0.005)].iloc[0]
C = pd.read_csv(f"{R}/compounding_d22.csv"); c = C[(C.series == "WF") & (C.B0 == 100)].iloc[0]
days = list(eq.index.astype(str)); x = np.arange(len(days))
plt.rcParams.update({"text.usetex": False}); plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.alpha": 0.25})
fig, ax = plt.subplots(2, 1, figsize=(11, 8), sharex=True, gridspec_kw=dict(height_ratios=[1, 1]))
ax[0].plot(x, eq.cum_pnl_fixed50.values, color="#2a6fbb", lw=2); ax[0].axhline(0, color="#888", lw=.8)
ax[0].set_ylabel("cumulative P&L, \\$ (fixed <= \\$50 per trade)")
ax[1].plot(x, eq.equity_100_compound.values, color="#1b8a5a", lw=2); ax[1].set_yscale("log"); ax[1].set_ylabel("bankroll \\$ (log), start \\$100, 25% stake")
first = {}
for i, d in enumerate(days): first.setdefault(d[:7], i)
for a in ax:
    for m, i in first.items():
        if i > 0: a.axvline(i - .5, color="#bbb", lw=.7, zorder=0)
ms = list(first.items())
for k, (m, i) in enumerate(ms):
    nx = ms[k + 1][1] if k + 1 < len(ms) else len(days)
    if nx - i >= 8: ax[1].text(i + .3, 0.01, pd.Timestamp(m + "-01").strftime("%b %y"), transform=ax[1].get_xaxis_transform(), fontsize=8, color="#666")
t0 = (f"Fixed \\$50 cap: {h.n:.0f} trades ({h.trades_per_day:.2f}/day), win rate {100*h.win_rate:.1f}%, {h.c_per_share:+.2f} c/share\n"
      f"Sharpe (daily x sqrt200) {h.sharpe200:.2f}  |  P&L \\${h.final_pnl:,.0f} over {len(days)} game days  |  max DD \\${h.max_dd:,.0f}")
t1 = (f"Compounding from \\$100 -> \\${c.final:,.0f}:  {c.geo_pct_day:+.2f}% per game day (geometric)\n"
      f"max DD {c.max_dd_pct:.0f}%  |  up days {c.up_days_pct:.0f}%  |  book-bound stakes {c.book_bound_pct:.0f}%")
for a, t in zip(ax, (t0, t1)): a.text(.015, .96, t, transform=a.transAxes, va="top", fontsize=9.5, bbox=dict(boxstyle="round,pad=.45", fc="white", ec="#bbb", alpha=.95))
ax[1].set_xlabel("NBA game day (off-season removed)")
fig.suptitle("NBA TOTALS-only lock harvest - walk-forward (monthly re-selection), feed delay 22 s + platform delay\n"
             "real Polymarket fills, fee max(real, 3%), +0.5c slip, 5-share min, prints <= \\$0.02 excluded", x=.01, ha="left", fontsize=10.5)
fig.tight_layout(rect=(0, 0, 1, .95)); fig.savefig(f"{R}/NBA_TOTALS_EQUITY_WF_D22.png", dpi=150); print("saved")
