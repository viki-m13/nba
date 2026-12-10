import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, pandas as pd
import wfworld  # path
from engine import daily_stats
ROOT = wfworld.ROOT; OUT = f"{ROOT}/results/wf"
R = json.load(open(f"{OUT}/wf_results.json"))
SUM = pd.DataFrame(R["summary"]); COMP = pd.DataFrame(R["comp"]); SEL = pd.DataFrame(R["sel"])
MON = pd.read_csv(f"{OUT}/wf_monthly.csv"); T = pd.read_csv(f"{OUT}/wf_trades.csv")
days = list(pd.read_csv(f"{OUT}/wf_equity_series.csv", index_col=0).index)


def md(df, fmt=None):
    cols = list(df.columns); out = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for _, r in df.iterrows():
        out.append("| " + " | ".join("" if (isinstance(v, float) and np.isnan(v)) else (f"{v:,.2f}" if isinstance(v, float) else str(v)) for v in r.values) + " |")
    return "\n".join(out)

L = []
A = L.append
A("# Walk-forward validation of the NBA lock-harvest strategy (2025-10-21 .. 2026-12-08)\n")
A("""**Honesty note.** The HOLD period (2026-03-01..2026-12-08) was already evaluated once with the frozen spec (C1 Sharpe 3.4). This walk-forward is a *second look* at those months
(and a first, fully walk-forward look at DEV/VAL months, which were however used to design the grid and the frozen configs). It validates the **procedure** - choosing settings
from past data only - and shows realistic month-by-month behaviour. It is **not** a fresh out-of-sample test, and with 16 grid configs picked by an expanding window it is
also a single path through noisy data: treat Sharpe figures as having wide error bars (a 263-day daily-Sharpe has a standard error of roughly +-0.9 on the sqrt(200) scale).

Spec (written before any result): `results/wf/WF_SPEC.md`; deviations/clarifications: `results/wf/DEVIATIONS.md`. Code: `src/wf/` (imports the frozen `src/strat/` engine unchanged).
Engine parity check: the rebuilt HOLD world reproduces `HOLD_RESULT.md` exactly (C1 3130 fills / 3.02 c/sh, C2 3275 / 2.81, C3 271 / 14.51 under market fee).

**Setup in one paragraph.** 16 grid configs (12 LOCK: {NONML, ALL6} x p_min {.95,.97,.98} x edge {.01,.02}; 4 EXACT: p_min {.98,.99} x edge {.005,.01}); d=15 s, TTL 20 s, max_fills 1, $50 cap,
pre-buzzer fills only. For each test month the config with the highest *expanding-window training* Sharpe (daily P&L at $50 cap, zero-filled over training game days, x sqrt200;
>= 50 training trades; tie -> higher c/share) is traded. **Headline fees = conservative: fee_rate = max(market fee_rate, 0.03)** (pre-March-2026 markets carry no fee fields). The
walk-forward starts with test month 2025-11 (trained on 2025-10 only, 8 game days). All series below are evaluated over the same 263 game days (2025-11-01..2026-12-08; 2025-10 is
training only). Note exact (EXACT-family) configs with p_min .98 vs .99 are the same trades (exact states have p = 1), so ties between them are resolved by grid order.
""")
# --- per month table
c = MON[(MON.fee == "cons") & (MON.series == "WF")].reset_index(drop=True)
c1 = MON[(MON.fee == "cons") & (MON.series == "fixed_C1_LOCK_NONML")].set_index("month")
sel = SEL[(SEL.fee == "cons") & (~SEL.ex2c.astype(bool))].set_index("month")
tab = pd.DataFrame(dict(test_month=c.month, chosen_config=c.cfg, train_trades=[int(sel.loc[m].n_train) for m in c.month], train_sharpe=[sel.loc[m].sharpe for m in c.month],
                        trades=c.trades, c_per_share=c.cps, win_rate=c.win, pnl_at_cap=c.pnl, sharpe_in_month=c.sharpe_month, worst_game=c.worst_game, fixedC1_pnl=[c1.loc[m].pnl for m in c.month], fixedC1_cps=[c1.loc[m].cps for m in c.month]))
A("## 1. Month-by-month (headline: conservative fees, selection under conservative fees)\n")
A(md(tab)); A("")
A(f"Sum of monthly P&L = ${tab.pnl_at_cap.sum():,.0f}. `sharpe_in_month` = within-month daily Sharpe x sqrt200 (very noisy, 5-30 days). Months where market-fee selection picks a different config: " +
  ", ".join(f"{m}: {sel.loc[m].chosen} (cons) vs {SEL[(SEL.fee=='mkt')&(~SEL.ex2c.astype(bool))&(SEL.month==m)].chosen.iloc[0]} (mkt)" for m in c.month if sel.loc[m].chosen != SEL[(SEL.fee=='mkt')&(~SEL.ex2c.astype(bool))&(SEL.month==m)].chosen.iloc[0]) + ".\n")
runner = sel[["chosen", "runner_up", "n_eligible"]].reset_index()
A("Selection detail (training top-3; Sharpe in brackets):\n"); A(md(runner)); A("")

# --- overall
def pick_rows(labels, fee):
    s = SUM[(SUM.fee == fee) & SUM.label.isin(labels)].set_index("label").loc[labels].reset_index()
    return pd.DataFrame(dict(series=s.label, trades=s.n, trades_per_day=s.trades_per_day, c_per_share=s.c_per_share, win=s.win_rate, pnl_at_cap=s.pnl, pnl_per_day=s.pnl_per_day,
                             sharpe_sqrt200=s.sharpe200, sharpe_sqrt252=s.sharpe252, game_t=s.t_game, worst_game=s.worst_game, worst_month=s.worst_month, max_drawdown=s.max_dd))
main = ["WF (start 2025-11)", "WF (start 2025-12)", "fixed C1_LOCK_NONML", "fixed C2_LOCK_ALL", "fixed C3_EXACT"]
A("## 2. Overall (263 game days from 2025-11; $50 cap; headline = conservative fees)\n")
A("### Conservative fees (headline)\n"); A(md(pick_rows(main, "cons"))); A("")
A("### Market's own fee_rate (NaN -> 0) for reference\n"); A(md(pick_rows(main, "mkt"))); A("")
A("The 'start 2025-12' variant has 232 game days (it is the main run with 2025-11 dropped; the Nov-2025 fold chose its config from only 8 training game days and 61 trades). "
  "Max drawdown is the peak-to-trough drop of cumulative $ P&L at the $50 cap. Game-clustered t is on per-game P&L of traded games.\n")
# HOLD-period slice
th = T[T.month >= "2026-03"].copy(); th["pnl"] = th.pnl_headline; th["px"] = th.px
hd_days = [d for d in days if d >= "2026-03-01"]
r = daily_stats(th, hd_days)
A(f"**Walk-forward restricted to the HOLD months (2026-03..2026-12, {len(hd_days)} days; conservative fees):** {r['n']} trades, {r['c_per_share']:.2f} c/share, Sharpe {r['sharpe200']:.2f}, "
  f"P&L ${r['pnl']:,.0f}, game-t {r['t_game']:.2f} - compare frozen C1 on HOLD: Sharpe 3.36, 3.02 c/share (market fees; conservative fees lower C1 by only ~0.1 Sharpe, see section 2). The walk-forward does not beat simply holding frozen C1 there.\n")

# --- sensitivity
sens_lab = ["WF (start 2025-11)", "WF ex price<=0.02 (post-filter)", "WF ex<=0.02 (selection redone ex<=0.02)", "WF +1c slip", "WF +2c slip", "WF d=30s",
            "fixed C1_LOCK_NONML", "fixed C1_LOCK_NONML ex<=0.02", "fixed C1_LOCK_NONML +1c slip", "fixed C1_LOCK_NONML d=30s",
            "fixed C3_EXACT", "fixed C3_EXACT ex<=0.02", "fixed C3_EXACT +1c slip", "fixed C3_EXACT d=30s"]
A("## 3. Sensitivity (conservative fees; chosen configs fixed from the baseline selection unless stated)\n")
s = pick_rows(sens_lab, "cons"); A(md(s)); A("")
A("Notes: 'ex price<=0.02' deletes every fill printed at <= $0.02 from the chosen trades (selection unchanged). The 'selection redone' row re-runs the expanding-window selection after removing those fills from training too, "
  "then also removes them from test trades - it picks different configs (see below) and is a *different* walk-forward path, not a pure sensitivity. +1c/+2c: fill price + slip for P&L (limit test unchanged, as in the frozen engine). d=30: signal = play + 30 s.\n")
sx = SEL[(SEL.fee == "cons") & (SEL.ex2c.astype(bool))][["month", "chosen", "n_train", "sharpe"]]
A("Chosen configs when selection is redone ex <=$0.02 prints:\n"); A(md(sx)); A("")

# --- compounding
A("## 4. Compounding (f = 0.25 of equity per signal, capped by real printed book capacity: 50 % of prints <= limit in a 10 s sweep; settle at last play + 600 s; conservative fees)\n")
cp = COMP[COMP.fee == "cons"][["label", "B0", "geo_growth_pct_day", "mean_daily_growth_pct", "final", "max_dd_pct", "n_stakes", "avg_stake", "book_bound_pct"]].rename(columns={"geo_growth_pct_day": "geo_mean_growth_%/day", "mean_daily_growth_pct": "arith_mean_%/day", "final": "final_equity", "max_dd_pct": "max_dd_%", "book_bound_pct": "stakes_limited_by_book_%"})
A(md(cp)); A("")
cm = COMP[COMP.fee == "mkt"][["label", "B0", "geo_growth_pct_day", "final", "max_dd_pct"]]
A("Market-fee walk-forward for reference:\n"); A(md(cm)); A("")
A("Capacity, not edge, is the limit: 94-100 % of stakes are book-bound, average stake is only $100-150 whatever the bankroll, so growth falls from ~1.8 %/day at $100 to ~0.4 %/day at $10k. "
  "The 20 %/day target is nowhere near met. The $100 geometric growth (~1.8 %/day, final x120 over 263 game days) is path-dependent and driven by the tiny starting size fitting inside the book (headline vs ex<=0.02: 1.84 vs 1.73 %/day).\n")

# --- hand checks
A("## 5. Hand-checks of 3 walk-forward trades (raw fills + ESPN plays)\n")
for h in R["hand"]:
    row = h["row"]
    A("```\n" + json.dumps(row, default=str, indent=1) + "\nstate play (the ESPN play that triggered the signal):\n" + json.dumps(h["state_play"], default=str) + "\nplays seq-1..seq+1:\n" + h["plays"] +
      "\nraw tape +-3 s of fill:\n" + h["tape"] + "\nindependent first-print-after-signal scan of raw fills: " + json.dumps(h["indep_first_print_after_signal"]) + "\n```")
A("In all three: signal ts = ESPN play wallclock + 15 s; the first raw print in our direction at ts >= signal+1 is the recorded fill (price <= limit, within 20 s); shares = min($50/px, 50 % of print size); "
  "fill precedes the game's last ESPN play; outcome matches `yes_final`.\n")

# --- findings
A("## 6. Reading the result\n")
A("""- The procedure stays profitable (the whole lock family is positive, so any reasonable pick is), but it does **not beat simply running frozen C1** on the same days (see section 2); the selection step adds noise rather than value. Selection by training Sharpe is
  dominated by the EXACT family while training data are DEV-like (very low variance, ~2 c/share) - Dec 2025..Mar 2026 trade only exact states and earn just ~$410 in four months - then flips to LOCK configs from 2026-04 as the
  training window accumulates lock-trade volume. In Nov-Dec 2026 it settles on L_ALL6_p0.95_e0.01 (includes moneyline, lowest p_min): 2026-11 earns only 0.6 c/share with the worst game of the whole walk-forward (-$273).
- Fold 2025-11 is a weak-evidence fold (one eligible config, 61 training trades) and contributes $619 of the $1,976 total (31 %), mostly in a handful of days; excluding it (start 2025-12) Sharpe falls to ~2.0.
- Concentration in odd prints: removing fills printed at <= $0.02 cuts P&L by about one third (headline 2.72 -> 1.82 c/share, Sharpe 2.6 -> 2.0); fixed C1 is much less affected (3.34 -> 2.78 c/share).
- Slippage: +1c leaves the walk-forward positive (1.77 c/share, Sharpe 1.7); +2c leaves 0.9 c/share and Sharpe 0.85 - the edge is about 2.7 c/share of cushion. d = 30 s cuts fills by ~23 % and Sharpe to 1.9.
- Month-by-month the strategy is positive in 9 of 11 months (losers: 2026-05 -$26, 2026-06 -$8), but some months are driven by a single day/odd print, so monthly signs are weak evidence.
- Sharpe (sqrt200) of the walk-forward headline is ~2.6 (2.0 from Dec 2025); fixed C1 over the same days ~4.1. Neither reaches the Sharpe 5 target; the ex<=0.02 *re-selected* path scores 4.8 but that is one of several
  paths examined and was not the pre-declared headline.
""")
A("Artifacts: `wf_equity_fixed_cap.png`, `wf_equity_compound.png`, `hold_equity_nogap.png`, `wf_trades.csv` (headline fills incl. pnl_headline), `wf_monthly.csv`, `wf_summary.csv`, `wf_compounding.csv`, `wf_selection.csv`, `wf_results.json`.\n")
open(f"{OUT}/WF_REPORT.md", "w").write("\n".join(L))
print("ok")
