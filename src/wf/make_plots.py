import os, sys
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
OUT = f"{ROOT}/results/wf"
COL = ["#2a6fbb", "#d9822b", "#2f9a5d", "#8a5ab8"]
plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.alpha": 0.25})


def decorate(ax, days, months_y=0.995):
    days = list(days); idx = {d: i for i, d in enumerate(days)}
    seen = set(); prev = None
    for i, d in enumerate(days):
        m = d[:7]
        if m not in seen:
            seen.add(m)
            if i > 0: ax.axvline(i - 0.5, color="#bbbbbb", lw=0.7, zorder=0)
            ax.text(i + 0.3, months_y, m[2:], transform=ax.get_xaxis_transform(), fontsize=7.5, color="#666666", va="top", rotation=90)
        if prev is not None and (pd.Timestamp(d) - pd.Timestamp(prev)).days > 20:
            ax.axvline(i - 0.5, color="#444444", lw=1.1, ls="--", zorder=1)
            ax.text(i - 0.5, 0.5, " off-season removed ", transform=ax.get_xaxis_transform(), rotation=90, ha="right", va="center", fontsize=8.5, color="#333333", backgroundcolor="white")
        prev = d
    ax.set_xlim(-1, len(days)); ax.set_xlabel("game-day index (consecutive NBA game days, off-season gap removed)")


# 1) fixed cap
S = pd.read_csv(f"{OUT}/wf_equity_series.csv", index_col=0)
days = list(S.index); x = np.arange(len(days))
fig, ax = plt.subplots(figsize=(11, 5.2))
for c, col in zip(S.columns, COL):
    ax.plot(x, S[c].values, label=f"{c.replace(chr(36), chr(92)+chr(36))}  (final \\${S[c].iloc[-1]:,.0f})", color=col, lw=1.8 if "WF" in c else 1.4, ls="-" if c.startswith("WF headline") else ("-" if c.startswith("WF") else "--"))
decorate(ax, days)
ax.set_ylabel("cumulative P&L, \\$"); ax.legend(loc="upper left", fontsize=9, frameon=False, bbox_to_anchor=(0.0, 0.88))
ax.set_title("Walk-forward lock harvest: cumulative P&L at \\$50/signal cap, conservative fees (fee_rate = max(market, 3%)), test days from 2025-11", fontsize=10.5)
fig.tight_layout(); fig.savefig(f"{OUT}/wf_equity_fixed_cap.png", dpi=120); plt.close(fig)

# 2) compounding
C = pd.read_csv(f"{OUT}/wf_compound_series_100.csv", index_col=0)
fig, ax = plt.subplots(figsize=(11, 5.2))
for c, col in zip(C.columns, COL):
    ax.plot(x, C[c].values, label=f"{c.replace(chr(36), chr(92)+chr(36))}  (final \\${C[c].iloc[-1]:,.0f})", color=col, lw=1.8)
ax.set_yscale("log"); decorate(ax, days)
ax.set_ylabel("equity, \\$ (log scale)"); ax.legend(loc="upper left", fontsize=9, frameon=False, bbox_to_anchor=(0.0, 0.88))
ax.set_title("Walk-forward compounding from \\$100: stake = min(25% of equity, cash, 50% of printed size <= limit), conservative fees", fontsize=10.5)
fig.tight_layout(); fig.savefig(f"{OUT}/wf_equity_compound.png", dpi=120); plt.close(fig)

# 3) frozen HOLD curves on a no-gap axis
hd = sorted(pd.read_parquet("/home/user/nbadata/wf_cache/markets_hold.parquet").drop_duplicates("espn_event_id").game_date.astype(str).unique())  # same definition as World.days
fig, ax = plt.subplots(figsize=(11, 5.2)); hx = np.arange(len(hd))
for nm, col in zip(["C1_LOCK_NONML", "C2_LOCK_ALL", "C3_EXACT"], COL):
    f = pd.read_csv(f"{ROOT}/results/strat/hold_fills_{nm}.csv"); f["day"] = f.day.astype(str)
    s = f.groupby("day").pnl.sum().reindex(hd, fill_value=0.0).cumsum()
    ax.plot(hx, s.values, label=f"{nm}  (final \\${s.iloc[-1]:,.0f})", color=col, lw=1.6)
decorate(ax, hd)
ax.set_ylabel("cumulative P&L, \\$"); ax.legend(loc="upper left", fontsize=9, frameon=False, bbox_to_anchor=(0.0, 0.88))
ax.set_title("Frozen HOLD run (2026-03-01..2026-12-08), $50/signal cap, each market's own fee_rate (re-plot of results/strat/hold_fills_*.csv)", fontsize=10.5)
fig.tight_layout(); fig.savefig(f"{OUT}/hold_equity_nogap.png", dpi=120); plt.close(fig)
print("ok")
