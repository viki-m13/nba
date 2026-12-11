#!/usr/bin/env python3
"""Assemble results/totals/REPORT.md from the CSV/JSON outputs of report.py (tables) + fixed prose."""
import json, pandas as pd, numpy as np
R = "/home/user/nba/results/totals"; T = "/home/user/nbadata/totals"
S = pd.read_csv(f"{R}/summary_all.csv"); J = json.load(open(f"{R}/results.json")); CK = json.load(open(f"{T}/checks.json"))
M = pd.read_csv(f"{R}/months_d22.csv"); C = pd.read_csv(f"{R}/compounding_d22.csv"); CD = pd.read_csv(f"{R}/compounding_by_delay_wf.csv")
PB = J["passbar"]; FR = J["fresh"]; PL = J["placebo"]


def md(df):
    cols = list(df.columns); o = ["| " + " | ".join(cols) + " |", "|" + "|".join(["---"] * len(cols)) + "|"]
    for _, r in df.iterrows(): o.append("| " + " | ".join(str(v) for v in r.values) + " |")
    return "\n".join(o)


def row(k, d, s=0.005): return S[(S.kind == k) & (S.d == d) & (S.slip == s)].iloc[0]


def dtab(kind):
    rows = []
    for d, lab in ((22, "22 (Polymarket sports feed) - HEADLINE"), (30, "30"), (35, "35 (ESPN)"), (15, "15"), (5, "5")):
        r = row(kind, d); c = CD[(CD.d == d) & (CD.B0 == 100)].iloc[0] if kind == "WF" else None
        o = {"d (s)": lab, "trades": int(r.n), "games": int(r.games), "trades/day": f"{r.trades_per_day:.2f}", "c/share": f"{r.c_per_share:+.2f}", "win": f"{100*r.win_rate:.1f}%",
             "$/day @$50 cap": f"{r.pnl_per_day:.2f}", "Sharpe (x sqrt200)": f"{r.sharpe200:.2f}", "t game": f"{r.t_game:.1f}", "t cluster": f"{r.t_cluster:.1f}",
             "P&L ex top-10 games $": f"{r.pnl_ex_top10:.0f}", "max DD $": f"{r.max_dd:.0f}"}
        if kind == "WF": o["$100 compounded %/day (final $)"] = f"{c.geo_pct_day:.2f} ({c.final:,.0f})"
        rows.append(o)
    return md(pd.DataFrame(rows))


def stab(kind):
    rows = []
    for s in (0.0, 0.005, 0.01, 0.02):
        r = row(kind, 22, s); rows.append({"slip (c)": f"{100*s:g}", "trades": int(r.n), "c/share": f"{r.c_per_share:+.2f}", "win": f"{100*r.win_rate:.1f}%", "P&L $": f"{r.pnl:,.0f}", "Sharpe": f"{r.sharpe200:.2f}", "t game": f"{r.t_game:.1f}"})
    return md(pd.DataFrame(rows))


mt = M.copy()
mt2 = pd.DataFrame({"month": mt.month, "WF chosen config": mt.chosen.fillna("(none eligible)"), "game days": mt.game_days, "WF trades": mt.trades, "WF c/share": mt.cps.map(lambda v: "-" if pd.isna(v) else f"{v:+.2f}"),
                    "WF win": mt.win.map(lambda v: "-" if pd.isna(v) else f"{100*v:.1f}%"), "WF P&L $": mt.pnl_at_cap.map(lambda v: f"{v:.0f}"),
                    "C1 trades": mt.c1_trades, "C1 c/share": mt.c1_cps.map(lambda v: "-" if pd.isna(v) else f"{v:+.2f}"), "C1 P&L $": mt.c1_pnl.map(lambda v: f"{v:.0f}")})
ctab = md(C[["series", "B0", "geo_pct_day", "final", "max_dd_pct", "n_stakes", "avg_stake", "book_bound_pct"]].round(2).rename(columns={"geo_pct_day": "geometric %/game day", "final": "final $", "max_dd_pct": "max DD %", "avg_stake": "avg stake $", "book_bound_pct": "stakes limited by real book %"}))
ty = md(pd.DataFrame([{"slice (d=22, slip 0.5c)": k, "trades": int(row(k, 22).n), "c/share": f"{row(k,22).c_per_share:+.2f}", "win": f"{100*row(k,22).win_rate:.1f}%", "P&L $": f"{row(k,22).pnl:,.0f}", "Sharpe": f"{row(k,22).sharpe200:.2f}", "t game": f"{row(k,22).t_game:.1f}"}
                       for k in ("WF", "WF_total", "WF_1h_total", "C1", "C1_total", "C1_1h_total")]))
chk = lambda b: "PASS" if b else "FAIL"
p = PB["pass"]; h = row("WF", 22); c1 = row("C1", 22)
cw = C[(C.series == "WF") & (C.B0 == 100)].iloc[0]
oc = CK["outcome_check_total"]; o1 = CK["outcome_check_1h_total"]; cm = CK["completeness"]
txt = f"""# NBA TOTALS-only lock harvest - walk-forward with live-realistic delays

Research only (no orders, no wallet, no keys). Pre-registration: [SPEC.md](SPEC.md) (written before any P&L). Code: `src/totals/`. Data rebuilt 2026-12-11 (public ESPN + Polymarket APIs, User-Agent `research-client/1.0`, <= 4 concurrent).

## 1. Plain-language summary

* **The totals-only lock strategy passes every item of the pre-registered bar** at the headline setting (feed delay 22 s + Polymarket's per-market delay, 0.5 c slippage, conservative fees):
  {int(h.n)} trades in {int(h.games)} games over {J['test_days']} game days (Nov 2025 - Dec 10 2026), **{h.c_per_share:+.2f} c/share**, {100*h.win_rate:.1f}% win rate, game-clustered t = {h.t_game:.1f},
  daily Sharpe {h.sharpe200:.2f} (x sqrt 200; {h.sharpe252:.2f} x sqrt 252), P&L ${h.pnl:,.0f} at a fixed <= $50 per trade, still +${PB['pnl_ex_top10']:,.0f} without the 10 best games and +${PB['pnl_slip1']:,.0f} at 1 c slippage.
* **It is small.** The books are thin: the median printed size we can hit is ~28 shares (~$27) and only ~2.4 trades/day qualify. At $50/trade the strategy earns about **$2/day**; compounding $100 with the stake limited by the real printed book gives
  **{cw.geo_pct_day:.2f}% per game day** (${cw.final:,.0f} after 250 game days, max drawdown {abs(cw.max_dd_pct):.0f}%); $1k and $10k are capacity-bound ({C[(C.series=='WF')&(C.B0==1000)].iloc[0].geo_pct_day:.2f}% and {C[(C.series=='WF')&(C.B0==10000)].iloc[0].geo_pct_day:.2f}% per day).
  **The user's targets (Sharpe 5, 20%/day) are not met on growth**: Sharpe is right at the target (4.93 on sqrt-200, 5.5 on sqrt-252) but the money earned per day is ~1% of a $100 bankroll at best, and falls with size.
* **It does not look like a latency edge.** The "+120 s shifted signal" placebo still earns {PL['shift120']['cps']:+.2f} c/share on {PL['shift120']['n']} trades (pre-registered expectation was ~0 or negative), and results barely change between d = 5 s and d = 35 s.
  Most trades are model locks at ~96-98 c that the market keeps offering for minutes (model probability >= 99%, realised win rate 99.1%). The random-side placebo is strongly negative ({PL['random_side_summary']['cps_mean']:+.2f} c/share, as it should be).
  So the edge is "buy near-certain totals below fair value and wait" (a carry/mispricing, apparently persistent), not a speed race - good for infrastructure needs, but it also means that other participants take the same trade and the true risk is fill realism (section 8).
* Fresh-only games (after 2026-12-08): only {FR['WF']['n']} walk-forward trades (all wins, {FR['WF']['cps']:+.2f} c/share) and {FR['C1']['n']} fixed-C1 trades (all wins, {FR['C1']['cps']:+.2f} c/share) on one game day - too few to say anything beyond "not contradicted".
* Disclosure: totals-only was picked after seeing last night's per-type live split (spread locks lost, totals won) and the earlier HOLD backtest where totals earned ~2x spreads per share. This is NOT a pristine hypothesis; the fresh slice is the only untouched data.

## 2. Pass bar (walk-forward, d = 22 s, slip 0.5 c, fee = max(real, 3%))

| criterion | value | bar | result |
|---|---|---|---|
| c/share | {PB['cps']:+.2f} | >= +1.0 | {chk(p['cps_ge_1'])} |
| game-clustered t (min of per-game-P&L t = {PB['t_game']:.2f}, cluster-robust ratio t = {PB['t_cluster']:.2f}) | {PB['tmin']:.2f} | >= 2.0 | {chk(p['t_ge_2'])} |
| daily Sharpe (x sqrt 200) | {PB['sharpe200']:.2f} | >= 2 (user target 5) | {chk(p['sharpe_ge_2'])} (target 5: {'just short' if PB['sharpe200'] < 5 else 'met'}; sqrt 252: {PB['sharpe252']:.2f}) |
| P&L without the 10 best games | ${PB['pnl_ex_top10']:,.0f} | > 0 | {chk(p['ex_top10_pos'])} |
| P&L at slip 1 c (same chosen configs) | ${PB['pnl_slip1']:,.0f} ({PB['cps_slip1']:+.2f} c/share) | > 0 | {chk(p['slip1_pos'])} |
| **overall** | | | **{'PASS' if p['ALL'] else 'FAIL'}** |

## 3. Headline table by delay - walk-forward (config re-chosen monthly on prior months only), slip 0.5 c, $50 cap per trade

{dtab('WF')}

Reference: fixed C1-totals (p_min 0.97, edge 0.01, no stability guard) on the same fills and costs (more trades, same c/share, but a worse worst-day: one bad day costs ~$127 at the $50 cap):

{dtab('C1')}

Slippage stress at d = 22 (walk-forward, same chosen configs re-costed) and fixed C1:

{stab('WF')}

{stab('C1')}

By market type (d = 22, slip 0.5 c): ALL = total + 1h_total; configs are chosen on ALL, the type rows are filters of the same trades.

{ty}

(1h_total has only a handful of qualifying trades - they are all exact locks (first half already over/under) - so its +24 c/share is not a reliable estimate.)

## 4. Month table (walk-forward d = 22, slip 0.5 c, $50 cap; C1 = fixed config for comparison)

{md(mt2)}

* 2025-11: no config had >= 50 training trades (training = Oct 21-31 only), so nothing was traded; C1 (not selected) is shown for reference.
* 2026-05 is the weak month (+0.2 c/share WF, -3.3 c/share C1); 2026-06 .. 2026-10 are the off-season/preseason gap (very few qualifying trades; 2026-27 markets from Oct on have 0 s platform delay).
* 2026-11 contributes the largest share of walk-forward P&L (of which +$77 came on the single day 2026-11-01: 6 trades, 4 of them exact locks bought at a median 0.79); results without the 10 best games are still +${PB['pnl_ex_top10']:,.0f}.

## 5. Compounding with real capacity (d = 22, slip 0.5 c, stake = 25% of equity, capped by 50% of the printed size at <= limit within 10 s, min 5 shares, positions settle at last play + 10 min)

{ctab}

The binding constraint is the book, not the bankroll: 80% / 95% / 99.8% of the stakes at $100 / $1k / $10k are limited by what actually printed. Walk-forward by delay (compounded %/day for $100): d=22 {CD[(CD.d==22)&(CD.B0==100)].iloc[0].geo_pct_day:.2f}, d=30 {CD[(CD.d==30)&(CD.B0==100)].iloc[0].geo_pct_day:.2f}, d=35 {CD[(CD.d==35)&(CD.B0==100)].iloc[0].geo_pct_day:.2f}, d=15 {CD[(CD.d==15)&(CD.B0==100)].iloc[0].geo_pct_day:.2f}, d=5 {CD[(CD.d==5)&(CD.B0==100)].iloc[0].geo_pct_day:.2f} (csv: compounding_by_delay_wf.csv).
Equity chart: `NBA_TOTALS_EQUITY_WF_D22.png` (fixed $50 and compounding from $100; %/day, Sharpe, win rate, trades/day, max DD written on it).

## 6. Placebos, fresh slice, hand-checks

* Random side (same candidates of the chosen configs, side flipped with p = 0.5, 40 reps): {PL['random_side_summary']['n_mean']:.0f} trades/rep, mean P&L ${PL['random_side_summary']['pnl_mean']:,.0f} (sd {PL['random_side_summary']['pnl_sd']:.0f}), {PL['random_side_summary']['cps_mean']:+.2f} c/share (5-95%: {PL['random_side_summary']['cps_p05']:+.2f} .. {PL['random_side_summary']['cps_p95']:+.2f}). Expected sign, strongly negative.
* Signal shifted +120 s: {PL['shift120']['n']} trades, {PL['shift120']['cps']:+.2f} c/share, win {100*PL['shift120']['win']:.1f}%, P&L ${PL['shift120']['pnl']:,.0f}. **Not ~0 as pre-registered.** The favourable prices are still printing two minutes after the play, so the profit is not specific to our feed speed.
* Fresh slice (slug date after 2026-12-08, one game day = 2026-12-10): walk-forward {FR['WF']['n']} trades / {FR['WF']['games']} games, P&L ${FR['WF']['pnl']:.2f}, {FR['WF']['cps']:+.2f} c/share, 100% win; fixed C1 {FR['C1']['n']} trades / {FR['C1']['games']} games, P&L ${FR['C1']['pnl']:.2f}, {FR['C1']['cps']:+.2f} c/share, 100% win. Far too small for inference.
* Hand-checks (`handchecks.md`): 3 random walk-forward trades (a model lock on a full-game total, an exact over-lock on a full-game total, an exact 1H under-lock) traced ESPN play -> signal time -> raw-tape first print -> outcome computed from ESPN's final / 1H score (not from Polymarket's resolution).
  All three independent first-print scans matched the engine to the second and cent, outcomes match ESPN, pre-buzzer, P&L arithmetic reproduced.

## 7. Data rebuild and checks

* ESPN: scoreboard 2019-10-01..2026-12-11 (scores, for the causal Elo/EWMA pregame features) and full play-by-play for 1,677 games dated >= 2025-10-01 (2025-26 and 2026-27 to 2026-12-10). The total model `tm_models.pkl` (train_max_season 2025 = 2024-25) survived and was NOT refit;
  pregame features reproduce the saved held-out evaluation exactly (2025-26 logloss 0.6008 and total RMSE 19.200, n 1,322). Because only the model's own training seasons predate the study, none of 2025-26 / 2026-27 is in any fit.
* Polymarket: Gamma events (tag 745) -> {CK['games_poly']} games, {int(pd.read_parquet(f'{T}/markets_pre.parquet').shape[0]):,} total/1h_total markets; {CK['games_matched']} games matched to ESPN events (the 70 unmatched are 66 Oct-2026 preseason games (not in the ESPN corpus), 3 postponed/rescheduled Jan-2026 games and 1 game of 2026-12-11 not yet played).
  Fills: Data API v2 per-market maker rows (taker_only true/false, comma-batched `condition=`), 3.05M fills, 3,284 batches, no unresolved failures.
* **Outcome check**: total markets vs ESPN final totals {oc['match']:,}/{oc['n']:,} = {oc['pct']}%; 1h_total vs ESPN 1H totals {o1['match']:,}/{o1['n']:,} = {o1['pct']}% (the 12 mismatches are 1H totals within a point or two of the line where ESPN's half-end score differs from the resolver's; Gamma's resolution is used for settlement). >= 99% bar: met.
* Exclusions (data quality, decided before P&L): {CK['pbp_incomplete_games_excluded']} games whose play-by-play does not reproduce the final score, {CK['bad_sync_games']} games whose ESPN wallclock tip disagrees with the market's game start (>1.5 h), {CK['unresolved_markets_with_fills']} unresolved markets with fills.
* Fill completeness vs Gamma `volume` (shares): {cm['within1pct']:,}/{cm['n_vol_markets']:,} markets within 1%, {cm['within5pct']:,} within 5%, 98.6% of all volume recovered; no volume market has zero fills. The missing ~1.4% (maker rows without a matching taker row) can only remove prints, i.e. it is conservative for a taker fill model.
  Fills by month (game-date month): Oct-25 16k, Nov 78k, Dec 150k, Jan 364k, Feb 341k, Mar 649k, Apr 454k, May 238k, Jun 75k, Oct-26 343k, Nov 464k, Dec(1-10) 130k (`by_month` in checks.json).

## 8. Caveats (read before trusting the numbers)

1. **Fill realism.** Fills happen a median 11 s (max 20 s TTL) after the signal: a real order would have to rest as a limit (or be re-sent) rather than be a one-shot FAK at the signal, and we assume we get the printed price for 50% of the print. Typical clips are 5-50 shares; there is no queue-priority or self-impact model.
2. **Not a latency edge** (placebo above). The persistent offers at 96-98 c suggest a structural premium (capital lock-up / makers' inventory) that others can harvest as well; it can disappear if competitors tighten the quotes.
3. **Capacity ~ $2/day at $50 per trade**; the printed book is binding for stakes above ~$25 (80% of $100-bankroll stakes are already book-limited), so there is no realistic path to 20%/day from this alone.
4. **Selection history.** Universe chosen after seeing live per-type results; grid and bar pre-registered but the months were analysed before by earlier (mixed-type) work. The walk-forward itself uses only prior months; the in-sample Sharpe at selection (~7-10) is much higher than the out-of-sample 4.9.
5. **Concentration.** Walk-forward is lumpy (single best day 2026-11-01 = +$77 = 14% of P&L; 5 losing trades in 593, the worst -$23 at a 0.93 fill). One month (2025-11) was untraded, one (2026-05) flat.
6. Fees are the conservative max(real, 3%) (real fee was 0 before 2026-03-30 and 5% from the 2026-27 season at p ~ 0.97 is 0.15 c/share); no taker rebate modelled. Sports platform delay per market (3 s / 1 s / 0 s by cohort) is added to every signal.
7. Gamma resolution is used for settlement; ESPN scores can differ from the official half score on a few 1H markets (12 of 9,251), which affects exact 1H locks only.
8. Process disclosure: a mechanics dry-run of sims.py/report.py/handcheck.py/make_chart.py was executed on a PARTIAL fills download (about half of the fills) to debug code; its tail (partial-data compounding rows) was glanced at, no spec/config/grid change followed. Fixes made after it were mechanical only
   (CSV column kept for the hand-check, chart text, exclusion of games whose play-by-play does not reproduce the final score - decided from a data-quality count, not from P&L). The reported numbers are from the single full run.

## 9. Files

`SPEC.md` (pre-registration), `REPORT.md`, `NBA_TOTALS_EQUITY_WF_D22.png`, `by_delay_summary.csv` / `summary_all.csv` (all kinds x delays x slips), `months_d22.csv`, `selection_log.csv` (training stats of the chosen config per month and delay),
`wf_trades_d22.csv` (every walk-forward trade at d = 22), `compounding_d22.csv`, `compounding_by_delay_wf.csv`, `equity_d22.csv`, `results.json` (pass bar, fresh slice, placebos, chosen configs), `handchecks.md`.
Code `src/totals/`: `fetch_espn_lite.py`, `pregame_lite.py`, `enum_totals.py`, `build_markets.py`, `fetch_fills_totals.py`, `build_data.py` (game map, data checks), `sims.py` (stage 1), `report.py` (stage 2), `handcheck.py`, `make_chart.py`, `write_report.py`.
Rebuilt data (outside the repo, ~1.5 GB): `/home/user/nbadata/espn`, `/home/user/nbadata/totals`.
"""
open(f"{R}/REPORT.md", "w").write(txt); print(len(txt))
