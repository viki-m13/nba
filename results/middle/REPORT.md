# NBA in-game "middling" on Polymarket - honest test with real prints (written 2026-12-10)

**Verdict: no.** The middle cannot be harvested at a profit that survives the pre-registered validation. Completing a middle (both legs filled) is rare (13% of one-leg entries) and,
when it happens, it is a *selected* outcome (the ladder moved our way), so the package P&L is the same as holding leg 1 alone (placebo "leg 1 only" earns the same). The DEV-selected configs
lost badly on VAL (Sharpe -4.0), the walk-forward is Sharpe 1.27 (game-clustered t 1.51, bootstrap 5-95% band -0.2..2.7) with **negative P&L once the 10 best games are removed**, and compounding at f=0.25 from \$100
makes 0.15%/game day vs the lock-harvest strategy's 1.72%/day (walk-forward Sharpe 2.0). It does **not** beat lock-harvest.

## 1. What was tested (see SPEC.md, written before any P&L; DEVIATIONS.md for the log)
Polymarket prints only (+ line / YES team / game start / fee / `yes_final` only to settle). Ladders: totals (Over L = "T > L") and margin ladder (spreads + moneyline = rung c=0); **middle = Up(c1) + Down(c2), c1<c2** (pays >= \$1 always, \$2 if c1<X<c2).
Note on economics: priced at fair value a middle costs 1 + P(middle) > \$1, so a *locked* (<= \$1) middle needs a stale/inverted ladder or a favourable move between legs - it is an arbitrage-like event, never a free edge on its own.
* **S-A static:** both legs fired together when the last prints of two rungs sum (fees included) to <= 1 (lock) or <= 1 + clip(P_middle_implied - 1c, 0, 4c) (ev); partners may be the moneyline.
* **S-B dynamic (legging in):** a >= 6c move of a total/spread rung over 120 s triggers leg 1 (fade = against the move, follow = with it); leg 2 = any other rung's opposite token that brings fee-inclusive cost <= 1 + eps within H = 900 s; fail rule hold or exit (sell leg 1 on real prints).
* **S-C (own variants):** ML-led stale-quote middles: after a >= 6c moneyline move, buy the spread rung (still at its old price, <40% of the expected shift) in the moneyline's direction, then complete with the opposite token (moneyline allowed as leg 2), take-profit +4c or exit.
* **Fills (all strategies, no exceptions):** decision = trigger print + d (2 s headline), fill = first real print strictly after the decision, in the needed direction, price <= limit (buy) / >= limit (sell), <= 50% of print size, within 10 s, \$50 per leg, >= 5 shares, band 0.05-0.95, fee = shares x max(rate, 3%) x p(1-p) per leg (conservative: the real fee was 0 before 2026-03-30), one print fills only one order. Partial pairs are in the P&L.
* **Splits:** DEV 2025-10-21..2025-12-31 (23 of 30 allowed configs used, `dev_configs.csv`), VAL 2026-01-01..02-28 (3 configs, run once, flag file `.val_done`), walk-forward over 2025-11..2026-12 with monthly re-selection from past months only (pool = the 23 DEV configs; expanding window; eligible if >=30 past packages and positive past P&L). **Disclosure: 2026-03..12 were already used for another NBA strategy but not for this one; 2025-11/12 are DEV months, 2026-01/02 are VAL months (reused here only because the walk-forward re-runs the pool), so only 2026-03..12 is fresh.**
* Data scale: in-game prints are sparse - a median total rung prints ~17 times in a whole game, a spread rung ~30 - versus ~2,700 for the moneyline. That sparsity, not the strategy logic, caps how often a second leg can be filled inside a 10 s TTL.

## 2. DEV (tuning; 23 configs, none hidden)

| config | packages | P&L $ | Sharpe | t (game) | c per $ | pkg/day | $/day | leg-2 filled | fully hedged | P&L ex top-10 games $ |
|---|---|---|---|---|---|---|---|---|---|---|
| SA_lock_T | 23 | -11 | -0.24 | -0.10 | -3.2 | 0.33 | -0.16 | 4.3% | 4.3% | -154 |
| SA_lock_M | 76 | 224 | 1.71 | 0.90 | 22.0 | 1.09 | 3.20 | 6.6% | 6.6% | -360 |
| SA_ev_T | 24 | -19 | -0.41 | -0.17 | -5.4 | 0.34 | -0.27 | 4.2% | 4.2% | -162 |
| SA_ev_M | 77 | 211 | 1.61 | 0.85 | 20.4 | 1.10 | 3.01 | 6.5% | 6.5% | -373 |
| SB_fade_T | 135 | -109 | -0.69 | -0.38 | -5.3 | 1.93 | -1.56 | 5.9% | 2.2% | -676 |
| SB_follow_T | 203 | 577 | 2.65 | 1.75 | 16.2 | 2.90 | 8.25 | 3.4% | 2.0% | -142 |
| SB_fade_M | 95 | 645 | 2.59 | 1.61 | 29.0 | 1.36 | 9.21 | 12.6% | 5.3% | -216 |
| SB_follow_M | 123 | 253 | 1.68 | 0.96 | 10.5 | 1.76 | 3.62 | 8.9% | 4.9% | -290 |
| SC_ml_hold | 33 | 228 | 2.51 | 1.44 | 37.0 | 0.47 | 3.26 | 15.2% | 6.1% | -122 |
| SC_ml_exit | 33 | 98 | 2.65 | 1.39 | 15.9 | 0.47 | 1.40 | 15.2% | 6.1% | -55 |
| SC_ml_tp | 33 | 101 | 2.69 | 1.44 | 16.3 | 0.47 | 1.44 | 15.2% | 6.1% | -52 |
| SC_ml_noMLpartner | 33 | 234 | 2.58 | 1.48 | 38.3 | 0.47 | 3.34 | 3.0% | 0.0% | -119 |
| SB_fade_M_J10 | 58 | 242 | 1.15 | 0.71 | 21.1 | 0.83 | 3.45 | 6.9% | 3.4% | -418 |
| SB_fade_M_eps02 | 95 | 619 | 2.48 | 1.54 | 27.2 | 1.36 | 8.84 | 14.7% | 5.3% | -250 |
| SB_fade_M_H1800 | 95 | 654 | 2.69 | 1.62 | 28.5 | 1.36 | 9.34 | 21.1% | 7.4% | -239 |
| SB_fade_M_exit | 95 | 818 | 3.27 | 1.95 | 36.8 | 1.36 | 11.69 | 12.6% | 5.3% | -176 |
| SB_follow_T_J10 | 140 | 336 | 2.28 | 1.34 | 13.7 | 2.00 | 4.81 | 3.6% | 2.1% | -230 |
| SB_follow_T_eps02 | 203 | 490 | 2.30 | 1.53 | 13.4 | 2.90 | 7.00 | 5.9% | 3.0% | -182 |
| SB_follow_T_H1800 | 203 | 575 | 2.63 | 1.75 | 16.1 | 2.90 | 8.21 | 5.4% | 3.4% | -145 |
| SB_follow_T_exit | 203 | 113 | 0.84 | 0.49 | 3.2 | 2.90 | 1.61 | 3.4% | 2.0% | -383 |
| SC_ml_J10 | 19 | 80 | 1.61 | 0.88 | 19.4 | 0.27 | 1.14 | 15.8% | 10.5% | -87 |
| SC_ml_eps02 | 33 | 220 | 2.42 | 1.39 | 35.2 | 0.47 | 3.14 | 18.2% | 12.1% | -131 |
| SC_ml_H1800 | 33 | 204 | 2.26 | 1.30 | 31.3 | 0.47 | 2.92 | 30.3% | 15.2% | -135 |

Reading: positive DEV Sharpe came almost entirely from a handful of games (P&L ex top-10 games is negative for every positive config) and from one-legged packages (hedged <= 12%). Pre-registered selection (>=100 packages, best DEV Sharpe, one per letter else next best)
left only B-follow-T variants eligible: SB_follow_T, SB_follow_T_H1800, SB_follow_T_eps02 (near-duplicates; this weakness of the rule is logged in DEVIATIONS.md).

## 3. VAL (each config tested once)

| config | packages | P&L $ | Sharpe | t (game) | c per $ | pkg/day | $/day | leg-2 filled | fully hedged | P&L ex top-10 games $ |
|---|---|---|---|---|---|---|---|---|---|---|
| SB_follow_T (DEV) | 203 | 577 | 2.65 | 1.75 | 16.2 | 2.90 | 8.25 | 3.4% | 2.0% | -142 |
| SB_follow_T_H1800 (DEV) | 203 | 575 | 2.63 | 1.75 | 16.1 | 2.90 | 8.21 | 5.4% | 3.4% | -145 |
| SB_follow_T_eps02 (DEV) | 203 | 490 | 2.30 | 1.53 | 13.4 | 2.90 | 7.00 | 5.9% | 3.0% | -182 |
| SB_follow_T (VAL) | 648 | -1,044 | -3.95 | -1.78 | -10.4 | 12.23 | -19.71 | 4.3% | 2.6% | -2,078 |
| SB_follow_T_H1800 (VAL) | 648 | -957 | -3.61 | -1.64 | -9.4 | 12.23 | -18.06 | 9.4% | 5.6% | -1,984 |
| SB_follow_T_eps02 (VAL) | 648 | -954 | -3.61 | -1.62 | -9.5 | 12.23 | -17.99 | 5.7% | 3.1% | -1,993 |

All three flip from DEV Sharpe +2.3..+2.6 to VAL Sharpe -3.6..-4.0 (VAL has 4x more packages per day: more prints). Leg 2 completes in only 4-9% of packages. The DEV result was noise on a thin sample.

## 4. Walk-forward (2025-11..2026-12), monthly re-selection from past data

| month | config chosen from past months | packages | P&L $ (\$50 cap) | game days |
|---|---|---|---|---|
| 2025-11 | flat (no eligible config) | 0 | 0 | 29 |
| 2025-12 | SB_follow_T_J10 | 110 | 197 | 30 |
| 2026-01 | SB_fade_M_exit | 194 | -139 | 31 |
| 2026-02 | SC_ml_tp | 39 | 121 | 22 |
| 2026-03 | SC_ml_tp | 83 | 73 | 31 |
| 2026-04 | SC_ml_tp | 75 | 64 | 27 |
| 2026-05 | SA_ev_T | 113 | 409 | 26 |
| 2026-06 | SC_ml_tp | 22 | 68 | 5 |
| 2026-10 | SC_ml_tp | 74 | 85 | 26 |
| 2026-11 | SC_ml_tp | 83 | -79 | 28 |
| 2026-12 | SC_ml_J10 | 3 | -2 | 8 |

| config | packages | P&L $ | Sharpe | t (game) | c per $ | pkg/day | $/day | leg-2 filled | fully hedged | P&L ex top-10 games $ |
|---|---|---|---|---|---|---|---|---|---|---|
| WF all test months | 796 | 796 | 1.27 | 1.51 | 5.6 | 3.03 | 3.03 | 13.1% | 7.2% | -166 |
|   of which 2025-11/12 (DEV months) | 110 | 197 | 1.54 | 0.84 | 10.9 | 1.86 | 3.33 | 4.5% | 2.7% | -339 |
|   of which 2026-01/02 (VAL months) | 233 | -19 | -0.14 | -0.09 | -0.6 | 4.40 | -0.35 | 9.4% | 5.6% | -436 |
|   of which 2026-03..12 (fresh for this strategy) | 453 | 618 | 1.67 | 1.47 | 6.9 | 3.00 | 4.09 | 17.0% | 9.1% | -249 |
|     2026-03..06 | 293 | 614 | 2.41 | 1.64 | 10.9 | 3.29 | 6.90 | 16.0% | 9.6% | -207 |
|     2026-10..12 | 160 | 4 | 0.03 | 0.02 | 0.1 | 2.58 | 0.06 | 18.8% | 8.1% | -350 |

Fixed single configs over the same test months (hindsight, for context only):

| config | packages | P&L $ | Sharpe | t (game) | c per $ | pkg/day | $/day | leg-2 filled | fully hedged | P&L ex top-10 games $ |
|---|---|---|---|---|---|---|---|---|---|---|
| SB_follow_T fixed, all test months | 3724 | -3,355 | -1.81 | -2.26 | -5.0 | 14.16 | -12.76 | 9.8% | 5.0% | -5,126 |
| SB_fade_M_exit fixed, all test months | 2858 | -243 | -0.22 | -0.25 | -0.5 | 10.87 | -0.92 | 16.9% | 8.5% | -1,910 |
| SC_ml_tp fixed, all test months | 511 | 770 | 2.21 | 2.43 | 7.5 | 1.94 | 2.93 | 18.2% | 8.4% | 119 |
| SC_ml_J10 fixed, all test months | 174 | 576 | 2.13 | 2.40 | 19.1 | 0.66 | 2.19 | 26.4% | 11.5% | 37 |
| SA_ev_T fixed, all test months | 875 | 1,454 | 1.41 | 1.63 | 10.1 | 3.33 | 5.53 | 8.2% | 8.2% | -203 |

The walk-forward leans on **SC_ml_tp** (the ML-led stale-quote family) in 6 of 11 months and on SA_ev_T in 2026-05 (+\$409, a single month = half of all WF P&L). The SC family is the only one positive in most periods (fixed SC_ml_tp: Sharpe 2.2, t=2.4 over all months, but only Sharpe 1.8 / t=1.5 on the fresh months, P&L ex top-10 games negative there, and it was the best of 23 tried configs, so the t does not survive a multiplicity haircut).
Its P&L is one-legged lead-lag (buy a stale spread quote after a moneyline jump), **not a middle**.

## 5. Headline statistics (walk-forward, conservative fees, d = 2 s, \$50 cap per leg)
* Sharpe (daily P&L zero-filled over 263 game days, x sqrt(200)): **1.27**; game-clustered t over all 1661 games: **1.51**; bootstrap 5/50/95% of Sharpe: -0.16 / 1.25 / 2.66.
* Cents per \$ of capital deployed (P&L / sum of leg costs): **5.6c**; packages/day: 3.03; **\$/day at \$50 cap: 3.03** (total \$796); win rate 57%; worst package \$-51.
* **Lock rate:** only 13.1% of packages got leg 2 (all of them net-of-fee locked by construction); fully hedged (leg 2 >= leg-1 shares) 7.2%; stayed one-legged and held 32.3%; closed by selling leg 1 59.7%. A qualifying cheap leg-2 print *appeared* in 37% of leg-1 entries (all configs pooled) but could be *filled* (after latency, within 10 s, >=5 shares) in only 16%.
* **P(middle hit), realised vs ladder-implied:** walk-forward n=104 two-legged packages: realised 6.7% vs implied 2.1%; pooled over all 23 configs (overlapping, not independent) n=6,235 net-locked pairs: realised 10.4% vs implied 4.6%. The lottery component is real and larger than the quote-implied probability, but conditional on the pair being completable (a selected state) and tiny relative to the one-legged losses.
  Completed net-locked pairs average +\$6.2 per package (+\$3.9 when the middle misses, +\$25.4 when it hits), yet the *unconditional* package mean is only +\$1.0 (WF): the 87% that never lock carry the downside.
* **Capital lock-up:** leg-1 fill to settlement 2.9 h on average (game end + 10 min), average package cost \$17.9, ~\$6.5 deployed on average over the clock.
* **Compounding (f = 0.25, package scale capped by 50% of the real print sizes, positions settle at game end + 10 min):**

| start | end | geometric growth per game day | max drawdown | Sharpe of daily equity returns (x sqrt200) |
|---|---|---|---|---|
| \$100 | \$147 | 0.15% | -71% | 0.93 |
| \$1,000 | \$1,426 | 0.14% | -43% | 0.74 |
| \$10,000 | \$10,348 | 0.01% | -14% | 0.25 |

(fresh months only, \$100: \$167, 0.34%/day over 151 days. Capacity bites above ~\$1k: stakes are capped by the thin spread/total prints, so growth per day falls roughly 10x from \$1k to \$10k.)
For reference the DEV-picked SB_follow_T fixed over all test months turns \$100 into \$18.

## 6. Placebos (same sequence of walk-forward configs; leg-2 logic altered)

| variant | packages | P&L $ | Sharpe | t | c per $ | leg-2 filled | ex top-10 $ |
|---|---|---|---|---|---|---|---|
| real rules (WF) | 796 | 796 | 1.27 | 1.51 | 5.6 | 13.1% | -166 |
| P1 random leg-2 timing | 774 | 657 | 1.19 | 1.39 | 4.8 | 6.8% | -175 |
| P2 leg 1 only, never leg 2 | 774 | 729 | 1.32 | 1.54 | 5.5 | 0.0% | -103 |
| P3 partner rungs from a random other game | 774 | 605 | 0.89 | 1.07 | 4.1 | 40.7% | -295 |

(For the strategy-A month (2026-05) P1/P3 are implemented as leg-1-only because A has no sequential leg 2.) **The placebos earn essentially the same P&L as the real rules**: the leg-2/middle machinery adds about +\$67 on a base of ~\$730 from leg 1 alone, well inside noise, while the cross-game placebo
"locks" 41% of the time (random cheap prints are plentiful) and its leg-2 P&L is negative. Whatever profit exists comes from leg 1 (momentum / stale quote), not from middling. On the DEV-picked SB_follow_T, P2 leg-1-only is +\$621 on DEV vs +\$577 real and -\$1,087 vs -\$1,044 on VAL.

## 7. Stress (walk-forward sequence)

| variant | packages | P&L $ | Sharpe | t | c per $ | leg-2 filled | ex top-10 $ |
|---|---|---|---|---|---|---|---|
| base d=2 s | 796 | 796 | 1.27 | 1.51 | 5.6 | 13.1% | -166 |
| latency d=1 s | 980 | 750 | 1.13 | 1.14 | 4.2 | 13.8% | -557 |
| latency d=5 s | 636 | 737 | 1.41 | 1.60 | 6.9 | 10.7% | -214 |
| +0.5c slippage per leg | 796 | 604 | 0.97 | 1.15 | 4.2 | 13.2% | -342 |
| +1c slippage per leg | 796 | 358 | 0.59 | 0.70 | 2.5 | 11.9% | -553 |
| +2c slippage per leg | 796 | -165 | -0.27 | -0.32 | -1.1 | 11.8% | -1,063 |
| exclude prints <= \$0.02 (and >= 0.98) | 794 | 869 | 1.38 | 1.65 | 6.1 | 13.1% | -94 |
| diagnostic: TTL 60 s instead of 10 s (not a spec headline) | 1702 | -152 | -0.16 | -0.20 | -0.5 | 13.9% | -1,384 |

P&L without the 10 best games is negative in every row (base: -\$166 of +\$796; the 10 best games made +\$961, the 10 worst lost -\$678). Slippage of +2c per leg wipes the P&L out (the per-package edge is below the cost of crossing). Latency does not rescue it (d=1: Sharpe 1.1; d=5: 1.4; non-monotone = noise).
Excluding prints <= 2c changes little (1.38). Longer TTL fills more legs but turns the strategy negative (Sharpe -0.16): more leg-1 entries are filled in the adverse states.

## 8. Hand-checked middles (raw print rows; full text in handcheck.txt)

```
=== package: cfg=SB_fade_M_exit game=151185 2026-01-14 ladder=M strat=B role(leg1)=D pnl=$30.98 hit=1.0 netlock=True
  leg B market 1186494 'Spread: Bulls (-5.5)' (spread, line=-5.5, YES=Bulls) token=NO fill ts=1768446384 px=0.1200 shares=30.00 fee_rate=0.03 fee=$0.095  final yes_final=0.0 token payoff=1
      raw fill row: ts=1768446380 yes_price=0.8800 size=50.00 tby=True  -> taker bought YES at token price 0.8800
      raw fill row: ts=1768446384 yes_price=0.8800 size=60.00 tby=False  -> taker bought NO at token price 0.1200
  leg B market 1136377 'Jazz vs. Bulls' (moneyline, line=nan, YES=Jazz) token=NO fill ts=1768446966 px=0.8400 shares=30.00 fee_rate=0.03 fee=$0.121  final yes_final=0.0 token payoff=1
      raw fill row: ts=1768446962 yes_price=0.1600 size=10.00 tby=False  -> taker bought NO at token price 0.8400
      raw fill row: ts=1768446962 yes_price=0.1600 size=30.00 tby=False  -> taker bought NO at token price 0.8400
      raw fill row: ts=1768446962 yes_price=0.1600 size=10.00 tby=False  -> taker bought NO at token price 0.8400
      raw fill row: ts=1768446962 yes_price=0.1600 size=5.00 tby=True  -> taker bought YES at token price 0.1600
      raw fill row: ts=1768446962 yes_price=0.1600 size=1339.33 tby=True  -> taker bought YES at token price 0.1600
      raw fill row: ts=1768446964 yes_price=0.1600 size=50.00 tby=False  -> taker bought NO at token price 0.8400
      raw fill row: ts=1768446964 yes_price=0.1600 size=20.00 tby=False  -> taker bought NO at token price 0.8400
      raw fill row: ts=1768446964 yes_price=0.1700 size=6.00 tby=True  -> taker bought YES at token price 0.1700
      raw fill row: ts=1768446964 yes_price=0.1700 size=5.00 tby=True  -> taker bought YES at token price 0.1700
      raw fill row: ts=1768446964 yes_price=0.1610 size=30.00 tby=False  -> taker bought NO at token price 0.8390
      raw fill row: ts=1768446964 yes_price=0.1600 size=13.96 tby=False  -> taker bought NO at token price 0.8400
      raw fill row: ts=1768446966 yes_price=0.1600 size=85.73 tby=False  -> taker bought NO at token price 0.8400
      raw fill row: ts=1768446966 yes_price=0.1800 size=1.22 tby=True  -> taker bought YES at token price 0.1800
      raw fill row: ts=1768446966 yes_price=0.1640 size=950.00 tby=False  -> taker bought NO at token price 0.8360
      raw fill row: ts=1768446966 yes_price=0.1710 size=50.00 tby=False  -> taker bought NO at token price 0.8290
      raw fill row: ts=1768446966 yes_price=0.1800 size=5.00 tby=True  -> taker bought YES at token price 0.1800
      raw fill row: ts=1768446966 yes_price=0.1600 size=10.00 tby=False  -> taker bought NO at token price 0.8400
      raw fill row: ts=1768446966 yes_price=0.1710 size=30.00 tby=False  -> taker bought NO at token price 0.8290
      raw fill row: ts=1768446966 yes_price=0.1800 size=8.78 tby=True  -> taker bought YES at token price 0.1800
      raw fill row: ts=1768446966 yes_price=0.1680 size=14.00 tby=False  -> taker bought NO at token price 0.8320
      raw fill row: ts=1768446966 yes_price=0.1670 size=58.00 tby=False  -> taker bought NO at token price 0.8330
      raw fill row: ts=1768446966 yes_price=0.1800 size=2.22 tby=True  -> taker bought YES at token price 0.1800
      raw fill row: ts=1768446966 yes_price=0.1680 size=37.00 tby=False  -> taker bought NO at token price 0.8320
  score=126-128 (away-home); sum of leg P&L after fees = $30.98 (matches package pnl $30.98)
=== package: cfg=SC_ml_tp game=234565 2026-03-05 ladder=M strat=C role(leg1)=D pnl=$1.16 hit=0.0 netlock=True
  leg B market 1504202 'Spread: Wizards (-2.5)' (spread, line=-2.5, YES=Wizards) token=NO fill ts=1772756873 px=0.5400 shares=32.97 fee_rate=0.03 fee=$0.246  final yes_final=0.0 token payoff=1
      raw fill row: ts=1772756869 yes_price=0.4600 size=24.50 tby=True  -> taker bought YES at token price 0.4600
      raw fill row: ts=1772756873 yes_price=0.4700 size=9.24 tby=False  -> taker bought NO at token price 0.5300
      raw fill row: ts=1772756873 yes_price=0.4600 size=9.00 tby=False  -> taker bought NO at token price 0.5400
      raw fill row: ts=1772756873 yes_price=0.4600 size=65.93 tby=False  -> taker bought NO at token price 0.5400
  leg B market 1454514 'Jazz vs. Wizards' (moneyline, line=nan, YES=Jazz) token=NO fill ts=1772757159 px=0.4100 shares=32.97 fee_rate=0.03 fee=$0.239  final yes_final=1.0 token payoff=0
      raw fill row: ts=1772757155 yes_price=0.6000 size=10.00 tby=True  -> taker bought YES at token price 0.6000
      raw fill row: ts=1772757155 yes_price=0.6000 size=8.00 tby=True  -> taker bought YES at token price 0.6000
      raw fill row: ts=1772757155 yes_price=0.6000 size=90.00 tby=True  -> taker bought YES at token price 0.6000
      raw fill row: ts=1772757157 yes_price=0.6000 size=25.00 tby=True  -> taker bought YES at token price 0.6000
      raw fill row: ts=1772757159 yes_price=0.5900 size=500.00 tby=False  -> taker bought NO at token price 0.4100
      raw fill row: ts=1772757159 yes_price=0.5900 size=10.00 tby=False  -> taker bought NO at token price 0.4100
      raw fill row: ts=1772757159 yes_price=0.5900 size=20.00 tby=False  -> taker bought NO at token price 0.4100
  score=122-112 (away-home); sum of leg P&L after fees = $1.16 (matches package pnl $1.16)
=== package: cfg=SB_fade_M_exit game=153302 2026-01-15 ladder=M strat=B role(leg1)=U pnl=$0.31 hit=0.0 netlock=True
  leg B market 1186514 'Spread: Celtics (-1.5)' (spread, line=-1.5, YES=Celtics) token=NO fill ts=1768526488 px=0.5600 shares=20.50 fee_rate=0.03 fee=$0.152  final yes_final=1.0 token payoff=0
      raw fill row: ts=1768526484 yes_price=0.4400 size=9.00 tby=True  -> taker bought YES at token price 0.4400
      raw fill row: ts=1768526488 yes_price=0.4400 size=41.00 tby=False  -> taker bought NO at token price 0.5600
  leg B market 1143456 'Celtics vs. Heat' (moneyline, line=nan, YES=Celtics) token=YES fill ts=1768526516 px=0.4100 shares=20.50 fee_rate=0.03 fee=$0.149  final yes_final=1.0 token payoff=1
      raw fill row: ts=1768526516 yes_price=0.4100 size=48.78 tby=True  -> taker bought YES at token price 0.4100
  score=119-114 (away-home); sum of leg P&L after fees = $0.31 (matches package pnl $0.31)
```

1 (hit): Bulls -5.5 NO at 0.12 + moneyline Jazz NO (Bulls win) at 0.84 = 0.96 + 0.7c fees, final 126-128 (margin 2) => pays \$2 on 30 shares, P&L +\$30.98.
2 (lock, middle missed): Wizards -2.5 NO 0.54 + Jazz-ML NO 0.41, Jazz won by 10 => exactly one leg pays, +\$1.16 = 5c locked less fees. 3: same pattern, +\$0.31 (a ~1.5c lock).
These are the *good* cases: a hit pays well, but 1-2c locks are smaller than one slippage tick.

## 9. Why it fails (mechanism)
1. A middle costs 1 + P(middle) at fair prices; a <= \$1 lock only exists when the ladder is stale or the market moved your way between the legs. Buying leg 1 and waiting is a truncated-winner bet: the lock fires after favourable moves, so the unlocked remainder is the losing set. The P&L equals leg 1's P&L (P2 placebo).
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
