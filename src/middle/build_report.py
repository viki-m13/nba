import sys,json; sys.path.insert(0,'/home/user/nba/src/middle')
import pandas as pd, numpy as np
R='/home/user/nba/results/middle'
a=json.load(open(f'{R}/all_stats.json')); cp=json.load(open(f'{R}/compound.json'))
d1=pd.read_csv(f'{R}/dev_round1.csv'); d2=pd.read_csv(f'{R}/dev_round2.csv'); dev=pd.concat([d1,d2]).set_index('name')
val=pd.read_csv(f'{R}/val_results.csv').set_index('name'); ch=json.load(open(f'{R}/wf_choices.json')); mt=pd.read_csv(f'{R}/wf_monthly.csv')
def f(x,k=2,pct=False):
    if x is None or (isinstance(x,float) and np.isnan(x)): return 'n/a'
    return f"{100*x:.{k}f}%" if pct else f"{x:,.{k}f}"
def row(name,s): return f"| {name} | {int(s['n'])} | {f(s['pnl'],0)} | {f(s['sharpe'])} | {f(s['t_game'])} | {f(s['c_per_dollar'],1)} | {f(s['pk_per_day'],2)} | {f(s['usd_per_day'],2)} | {f(s.get('leg2_filled',np.nan),1,True)} | {f(s.get('hedged',np.nan),1,True)} | {f(s.get('pnl_ex_top10',np.nan),0)} |"
H="| config | packages | P&L $ | Sharpe | t (game) | c per $ | pkg/day | $/day | leg-2 filled | fully hedged | P&L ex top-10 games $ |\n|---|---|---|---|---|---|---|---|---|---|---|"
def tbl(items): return H+"\n"+"\n".join(row(n,s) for n,s in items)
W=a['WF|ALL']
L=[]
L.append(f"""# NBA in-game "middling" on Polymarket - honest test with real prints (written 2026-12-10)

**Verdict: no.** The middle cannot be harvested at a profit that survives the pre-registered validation. Completing a middle (both legs filled) is rare (13% of one-leg entries) and,
when it happens, it is a *selected* outcome (the ladder moved our way), so the package P&L is the same as holding leg 1 alone (placebo "leg 1 only" earns the same). The DEV-selected configs
lost badly on VAL (Sharpe -4.0), the walk-forward is Sharpe {f(W['sharpe'],2)} (game-clustered t {f(W['t_game'],2)}, bootstrap 5-95% band -0.2..2.7) with **negative P&L once the 10 best games are removed**, and compounding at f=0.25 from \\$100
makes {f(100*cp['100']['growth_per_day'],2)}%/game day vs the lock-harvest strategy's 1.72%/day (walk-forward Sharpe 2.0). It does **not** beat lock-harvest.

## 1. What was tested (see SPEC.md, written before any P&L; DEVIATIONS.md for the log)
Polymarket prints only (+ line / YES team / game start / fee / `yes_final` only to settle). Ladders: totals (Over L = "T > L") and margin ladder (spreads + moneyline = rung c=0); **middle = Up(c1) + Down(c2), c1<c2** (pays >= \\$1 always, \\$2 if c1<X<c2).
Note on economics: priced at fair value a middle costs 1 + P(middle) > \\$1, so a *locked* (<= \\$1) middle needs a stale/inverted ladder or a favourable move between legs - it is an arbitrage-like event, never a free edge on its own.
* **S-A static:** both legs fired together when the last prints of two rungs sum (fees included) to <= 1 (lock) or <= 1 + clip(P_middle_implied - 1c, 0, 4c) (ev); partners may be the moneyline.
* **S-B dynamic (legging in):** a >= 6c move of a total/spread rung over 120 s triggers leg 1 (fade = against the move, follow = with it); leg 2 = any other rung's opposite token that brings fee-inclusive cost <= 1 + eps within H = 900 s; fail rule hold or exit (sell leg 1 on real prints).
* **S-C (own variants):** ML-led stale-quote middles: after a >= 6c moneyline move, buy the spread rung (still at its old price, <40% of the expected shift) in the moneyline's direction, then complete with the opposite token (moneyline allowed as leg 2), take-profit +4c or exit.
* **Fills (all strategies, no exceptions):** decision = trigger print + d (2 s headline), fill = first real print strictly after the decision, in the needed direction, price <= limit (buy) / >= limit (sell), <= 50% of print size, within 10 s, \\$50 per leg, >= 5 shares, band 0.05-0.95, fee = shares x max(rate, 3%) x p(1-p) per leg (conservative: the real fee was 0 before 2026-03-30), one print fills only one order. Partial pairs are in the P&L.
* **Splits:** DEV 2025-10-21..2025-12-31 (23 of 30 allowed configs used, `dev_configs.csv`), VAL 2026-01-01..02-28 (3 configs, run once, flag file `.val_done`), walk-forward over 2025-11..2026-12 with monthly re-selection from past months only (pool = the 23 DEV configs; expanding window; eligible if >=30 past packages and positive past P&L). **Disclosure: 2026-03..12 were already used for another NBA strategy but not for this one; 2025-11/12 are DEV months, 2026-01/02 are VAL months (reused here only because the walk-forward re-runs the pool), so only 2026-03..12 is fresh.**
* Data scale: in-game prints are sparse - a median total rung prints ~17 times in a whole game, a spread rung ~30 - versus ~2,700 for the moneyline. That sparsity, not the strategy logic, caps how often a second leg can be filled inside a 10 s TTL.

## 2. DEV (tuning; 23 configs, none hidden)
""")
L.append(tbl([(n,dict(dev.loc[n])) for n in dev.index]))
L.append("""
Reading: positive DEV Sharpe came almost entirely from a handful of games (P&L ex top-10 games is negative for every positive config) and from one-legged packages (hedged <= 12%). Pre-registered selection (>=100 packages, best DEV Sharpe, one per letter else next best)
left only B-follow-T variants eligible: SB_follow_T, SB_follow_T_H1800, SB_follow_T_eps02 (near-duplicates; this weakness of the rule is logged in DEVIATIONS.md).

## 3. VAL (each config tested once)
""")
v=[(f"{n} (DEV)",a[f'STR|base|{n}|DEV']) for n in val.index]+[(f"{n} (VAL)",a[f'STR|base|{n}|VAL']) for n in val.index]
L.append(tbl(v))
L.append("""
All three flip from DEV Sharpe +2.3..+2.6 to VAL Sharpe -3.6..-4.0 (VAL has 4x more packages per day: more prints). Leg 2 completes in only 4-9% of packages. The DEV result was noise on a thin sample.

## 4. Walk-forward (2025-11..2026-12), monthly re-selection from past data
""")
L.append("| month | config chosen from past months | packages | P&L $ (\\$50 cap) | game days |\n|---|---|---|---|---|")
for r in mt.itertuples(): L.append(f"| {r.month} | {r.cfg if isinstance(r.cfg,str) else 'flat (no eligible config)'} | {r.n} | {r.pnl:,.0f} | {r.days} |")
L.append("\n"+tbl([("WF all test months",a['WF|ALL']),("  of which 2025-11/12 (DEV months)",a['WF|DEVm']),("  of which 2026-01/02 (VAL months)",a['WF|VALm']),("  of which 2026-03..12 (fresh for this strategy)",a['WF|FRESH']),("    2026-03..06",a['WF|FRESH_2026-03..06']),("    2026-10..12",a['WF|FRESH_2026-10..12'])]))
fx=[(f"{n} fixed, all test months",a[f'FIX|{n}|ALL']) for n in ['SB_follow_T','SB_fade_M_exit','SC_ml_tp','SC_ml_J10','SA_ev_T']]
L.append("\nFixed single configs over the same test months (hindsight, for context only):\n\n"+tbl(fx))
L.append(f"""
The walk-forward leans on **SC_ml_tp** (the ML-led stale-quote family) in 6 of 11 months and on SA_ev_T in 2026-05 (+\\$409, a single month = half of all WF P&L). The SC family is the only one positive in most periods (fixed SC_ml_tp: Sharpe 2.2, t=2.4 over all months, but only Sharpe 1.8 / t=1.5 on the fresh months, P&L ex top-10 games negative there, and it was the best of 23 tried configs, so the t does not survive a multiplicity haircut).
Its P&L is one-legged lead-lag (buy a stale spread quote after a moneyline jump), **not a middle**.

## 5. Headline statistics (walk-forward, conservative fees, d = 2 s, \\$50 cap per leg)
* Sharpe (daily P&L zero-filled over {W['n_days']} game days, x sqrt(200)): **{f(W['sharpe'])}**; game-clustered t over all {W['n_games']} games: **{f(W['t_game'])}**; bootstrap 5/50/95% of Sharpe: -0.16 / 1.25 / 2.66.
* Cents per \\$ of capital deployed (P&L / sum of leg costs): **{f(W['c_per_dollar'],1)}c**; packages/day: {f(W['pk_per_day'],2)}; **\\$/day at \\$50 cap: {f(W['usd_per_day'],2)}** (total \\${f(W['pnl'],0)}); win rate {f(W['win'],0,True)}; worst package \\${f(W['worst'],0)}.
* **Lock rate:** only {f(W['leg2_filled'],1,True)} of packages got leg 2 (all of them net-of-fee locked by construction); fully hedged (leg 2 >= leg-1 shares) {f(W['hedged'],1,True)}; stayed one-legged and held {f(W['one_legged'],1,True)}; closed by selling leg 1 {f(W['exited'],1,True)}. A qualifying cheap leg-2 print *appeared* in {f(14836/40070,0,True)} of leg-1 entries (all configs pooled) but could be *filled* (after latency, within 10 s, >=5 shares) in only {f(6361/40070,0,True)}.
* **P(middle hit), realised vs ladder-implied:** walk-forward n=104 two-legged packages: realised {f(W['hit_real'],1,True)} vs implied {f(W['hit_impl'],1,True)}; pooled over all 23 configs (overlapping, not independent) n=6,235 net-locked pairs: realised 10.4% vs implied 4.6%. The lottery component is real and larger than the quote-implied probability, but conditional on the pair being completable (a selected state) and tiny relative to the one-legged losses.
  Completed net-locked pairs average +\\$6.2 per package (+\\$3.9 when the middle misses, +\\$25.4 when it hits), yet the *unconditional* package mean is only +\\$1.0 (WF): the 87% that never lock carry the downside.
* **Capital lock-up:** leg-1 fill to settlement {f(W['lockup_h'],1)} h on average (game end + 10 min), average package cost \\${cp['capital']['cost_per_pkg']:.1f}, ~\\${cp['capital']['avg_concurrent_cost']:.1f} deployed on average over the clock.
* **Compounding (f = 0.25, package scale capped by 50% of the real print sizes, positions settle at game end + 10 min):**

| start | end | geometric growth per game day | max drawdown | Sharpe of daily equity returns (x sqrt200) |
|---|---|---|---|---|
| \\$100 | \\${cp['100']['final']:,.0f} | {100*cp['100']['growth_per_day']:.2f}% | {100*cp['100']['maxdd']:.0f}% | {cp['100']['sharpe_eq']:.2f} |
| \\$1,000 | \\${cp['1000']['final']:,.0f} | {100*cp['1000']['growth_per_day']:.2f}% | {100*cp['1000']['maxdd']:.0f}% | {cp['1000']['sharpe_eq']:.2f} |
| \\$10,000 | \\${cp['10000']['final']:,.0f} | {100*cp['10000']['growth_per_day']:.2f}% | {100*cp['10000']['maxdd']:.0f}% | {cp['10000']['sharpe_eq']:.2f} |

(fresh months only, \\$100: \\${cp['fresh_100']['final']:,.0f}, {100*cp['fresh_100']['growth_per_day']:.2f}%/day over {cp['fresh_100']['days']} days. Capacity bites above ~\\$1k: stakes are capped by the thin spread/total prints, so growth per day falls roughly 10x from \\$1k to \\$10k.)
For reference the DEV-picked SB_follow_T fixed over all test months turns \\$100 into \\${cp['fixed_SB_follow_T_100']['final']:,.0f}.

## 6. Placebos (same sequence of walk-forward configs; leg-2 logic altered)
""")
def prow(lab,key):
    s=a[key]; return f"| {lab} | {int(s['n'])} | {f(s['pnl'],0)} | {f(s['sharpe'])} | {f(s['t_game'])} | {f(s['c_per_dollar'],1)} | {f(s['leg2_filled'],1,True)} | {f(s['pnl_ex_top10'],0)} |"
PH="| variant | packages | P&L $ | Sharpe | t | c per $ | leg-2 filled | ex top-10 $ |\n|---|---|---|---|---|---|---|---|"
L.append(PH+"\n"+"\n".join([prow('real rules (WF)','STR|base|WF|ALL'),prow('P1 random leg-2 timing','STR|p_rand|WF|ALL'),prow('P2 leg 1 only, never leg 2','STR|p_leg1|WF|ALL'),prow('P3 partner rungs from a random other game','STR|p_xgame|WF|ALL')]))
L.append("""
(For the strategy-A month (2026-05) P1/P3 are implemented as leg-1-only because A has no sequential leg 2.) **The placebos earn essentially the same P&L as the real rules**: the leg-2/middle machinery adds about +\\$67 on a base of ~\\$730 from leg 1 alone, well inside noise, while the cross-game placebo
"locks" 41% of the time (random cheap prints are plentiful) and its leg-2 P&L is negative. Whatever profit exists comes from leg 1 (momentum / stale quote), not from middling. On the DEV-picked SB_follow_T, P2 leg-1-only is +\\$621 on DEV vs +\\$577 real and -\\$1,087 vs -\\$1,044 on VAL.

## 7. Stress (walk-forward sequence)
""")
srows=[prow('base d=2 s','STR|base|WF|ALL'),prow('latency d=1 s','STR|d1|WF|ALL'),prow('latency d=5 s','STR|d5|WF|ALL'),prow('+0.5c slippage per leg','STR|s05|WF|ALL'),prow('+1c slippage per leg','STR|s10|WF|ALL'),prow('+2c slippage per leg','STR|s20|WF|ALL'),prow('exclude prints <= \\$0.02 (and >= 0.98)','STR|excl|WF|ALL'),prow('diagnostic: TTL 60 s instead of 10 s (not a spec headline)','STR|ttl60|WF|ALL')]
L.append(PH+"\n"+"\n".join(srows))
L.append("""
P&L without the 10 best games is negative in every row (base: -\\$166 of +\\$796; the 10 best games made +\\$961, the 10 worst lost -\\$678). Slippage of +2c per leg wipes the P&L out (the per-package edge is below the cost of crossing). Latency does not rescue it (d=1: Sharpe 1.1; d=5: 1.4; non-monotone = noise).
Excluding prints <= 2c changes little (1.38). Longer TTL fills more legs but turns the strategy negative (Sharpe -0.16): more leg-1 entries are filled in the adverse states.

## 8. Hand-checked middles (raw print rows; full text in handcheck.txt)
""")
L.append("```\n"+open(f'{R}/handcheck.txt').read()+"\n```")
L.append("""
1 (hit): Bulls -5.5 NO at 0.12 + moneyline Jazz NO (Bulls win) at 0.84 = 0.96 + 0.7c fees, final 126-128 (margin 2) => pays \\$2 on 30 shares, P&L +\\$30.98.
2 (lock, middle missed): Wizards -2.5 NO 0.54 + Jazz-ML NO 0.41, Jazz won by 10 => exactly one leg pays, +\\$1.16 = 5c locked less fees. 3: same pattern, +\\$0.31 (a ~1.5c lock).
These are the *good* cases: a hit pays well, but 1-2c locks are smaller than one slippage tick.

## 9. Why it fails (mechanism)
1. A middle costs 1 + P(middle) at fair prices; a <= \\$1 lock only exists when the ladder is stale or the market moved your way between the legs. Buying leg 1 and waiting is a truncated-winner bet: the lock fires after favourable moves, so the unlocked remainder is the losing set. The P&L equals leg 1's P&L (P2 placebo).
2. Spread/total rungs print ~every 6 min, so even when a cheap opposite token prints, filling it after 2 s latency within 10 s at <= limit succeeds only ~40% of the time (13% of all entries vs 31% opportunity).
3. Fees (3% x p(1-p), ~0.75c a leg at 0.5) plus crossing the ask on two legs consume 2-3c; locked profits are 1-5c. +1c slippage cuts the Sharpe by half, +2c kills it.
4. The only repeated pattern (moneyline jump -> stale spread quote) is a one-leg lead-lag trade already visible on the moneyline; it is modest (fixed SC_ml_tp t ~2.4 over 11 months, ~1.5 fresh) and lumpy.

## 10. Caveats
* Prints-only fills: no order-book depth or queue; sells use opposite-direction prints; one print fills one order; one print per leg (no multi-print sweeps), which understates fillable size and leg-2 completion.
* In-game window is `game_start_ts .. +3.5 h` (no game clock), trades are entered only inside it; settlement of unsold positions uses `yes_final`.
* Fee 3% applied to all months (the real fee was 0 until 2026-03-30; later markets carry 3% or 5% - 5% would be worse). Used `max(market rate, 3%)` as specified.
* 23 DEV configs were tried; no multiplicity correction is applied to the quoted t-stats, so the positive ones are upper bounds.
* The VAL months were re-used as walk-forward test months (the pool is re-run on them); only the three-config VAL test is a one-shot.

## 11. Files
`src/middle/` (load.py, sim.py, stats.py, comp.py, cfgs.py, run_round.py, select_val.py, run_val.py, run_pool.py, wf.py, analyze.py, final.py, handcheck.py, build_report.py, budget.py) ; `results/middle/`: SPEC.md, DEVIATIONS.md, dev_configs.csv, dev_round1/2.csv, val_results.csv, wf_choices.json, wf_monthly.csv, wf_packages.csv, wf_equity_100.csv, all_stats.json, compound.json, handcheck.txt, MIDDLE_EQUITY.png. Caches (not in repo): `/home/user/nbadata/middle_cache` (~100 MB).
Reproduce: `python3 src/middle/run_round.py` (DEV round 1) -> round 2 (round2.json) -> `select_val.py` -> `run_val.py` -> `run_pool.py base` and stress tags -> `analyze.py` -> `final.py` -> `handcheck.py` -> `build_report.py`.
""")
open(f'{R}/REPORT.md','w').write("\n".join(L)); print('written')
