"""Part C: results/exec/NBA_EQUITY_MS.png (style of results/wf/NBA_EQUITY_FINAL.png)."""
import json
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
OUT = "/home/user/nba/results/exec"
H = json.load(open(f"{OUT}/headline.json")); h = H["headline"]
eq = pd.read_csv(f"{OUT}/headline_equity_100.csv", index_col=0).equity
days = list(eq.index.astype(str)); x = np.arange(len(days))
plt.rcParams.update({"font.size": 10.5, "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.alpha": 0.25})
fig, ax = plt.subplots(figsize=(11, 5.5))
ax.plot(x, eq.values, color="#2a6fbb", lw=2.2)
ax.set_yscale("log")
# month lines + labels
first = {}
for i, d in enumerate(days):
    first.setdefault(d[:7], i)
mons = list(first.items())
for k, (m, i) in enumerate(mons):
    if i > 0: ax.axvline(i - 0.5, color="#aaaaaa", lw=0.8, zorder=0)
    nxt = mons[k + 1][1] if k + 1 < len(mons) else len(days)
    lab = pd.Timestamp(m + "-01").strftime("%b %y")
    ax.text(i + 0.4, 0.012 + (0.045 if (nxt - i) < 9 else 0.0), lab, transform=ax.get_xaxis_transform(), fontsize=8, color="#666666", va="bottom")
ax.set_xlim(-8, len(days) + 4); ax.set_ylim(80, 2.2e5)
ax.set_xlabel("NBA game day (off-season removed)"); ax.set_ylabel("bankroll (\\$, log scale)")
fin = float(eq.iloc[-1])
txt = (f"Start \\$100  →  end \\${fin:,.0f}   ({len(days)} game days, Nov 2025 – Dec 2026)\n"
       f"Avg growth: {h['c100_geo_pct_day']:.2f}% per game day (compounded)\n"
       f"Max drawdown: −{abs(h['c100_max_dd_pct']):.0f}%   ·   Up days: {h['c100_up_days_pct']:.0f}%\n"
       f"Sharpe (daily, ×√200): {h['sharpe200']:.1f}   ·   Win rate: {100*h['win_rate']:.1f}%\n"
       f"Trades/day: {h['trades_per_day']:.1f}   ·   Profit: +{h['c_per_share']:.1f}¢/share after fees")
ax.text(0.015, 0.975, txt, transform=ax.transAxes, va="top", ha="left", fontsize=10.5,
        bbox=dict(boxstyle="round,pad=0.5", fc="white", ec="#bbbbbb", alpha=0.95))
fig.suptitle("NBA lock strategy \u2014 walk-forward, real Polymarket fills, millisecond-execution model (1 s + platform delay)\n"
             "Real fees, +0.5\u00a2 slippage, 5-share min, odd \u2264\\$0.02 prints excluded; stake 25% of bankroll, capped by real book; settings re-chosen monthly",
             x=0.012, ha="left", fontsize=10, y=0.985)
fig.tight_layout(rect=(0, 0, 1, 0.94))
fig.savefig(f"{OUT}/NBA_EQUITY_MS.png", dpi=160)
print("saved", fin, h["c100_geo_pct_day"], h["c100_max_dd_pct"], h["c100_up_days_pct"], h["sharpe200"], h["win_rate"], h["trades_per_day"], h["c_per_share"])
