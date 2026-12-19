# NBA on Polymarket — handoff (start here)

Repo `viki-m13/nba`, branch **`claude/gallant-gates-tegvt8`** (not merged to main). Everything below is in this branch.
Research only: no live orders have ever been placed by this work, and the live bot (`viki-m13/money-poly-bot`) was not touched.

## 1. The one strategy that passed: totals-only "lock harvest"

**Read first:** `results/totals/REPORT.md` (results), `results/totals/SPEC.md` (exact rules, written before any P&L),
`results/totals/NBA_TOTALS_EQUITY_WF_D22.png` (equity chart), `results/totals/handchecks.md` (3 trades traced end to end).

### What it does
During a live NBA game, when the score and clock make a game **total** (Over/Under X points) or a **first-half total**
almost certain, buy the near-certain side on Polymarket if it can be bought cheaply enough. Hold to settlement.

### Exact rule (as backtested)
1. After every play, game state = score, clock, margin, fouls, possession (from a score feed).
2. Full-game totals: `p = P(final total > line)` from the total model `src/espn/tm.py` (`p_total_over`), params
   `src/espn/params/tm_models.pkl`, fit on seasons ≤ 2024-25 only. First-half totals: model-free (1H score already above
   the line, or the half is over).
3. Candidate if `p ≥ p_min` (buy Over/YES) or `1 − p ≥ p_min` (buy Under/NO).
4. Limit price = `p_side − edge`, rounded down to the tick.
5. Signal time = play wallclock + **22 s** (Polymarket sports-feed delay) + market `secondsDelay` (+ N s if the
   score-stability guard is on).
6. Fill = first real trade in our direction 1–20 s after the signal at a price ≤ limit. Size = min($50, 50% of that
   trade), ≥ 5 shares. Trades at ≤ $0.02 are ignored. One fill per market side. Nothing after the game's last play.
7. Costs: taker fee `shares × rate × p × (1−p)` with rate = max(market's real rate, 3%), plus 0.5¢ slippage.
8. Grid (8 configs): `p_min ∈ {0.97, 0.99}`, `edge ∈ {0.01, 0.02}`, guard `N ∈ {0, 10}` s. The config is re-picked
   each month using only earlier months (`results/totals/selection_log.csv`). Mostly chosen: p_min 0.99, edge 0.01–0.02, N 0.

### Results (walk-forward Nov 2025 – Dec 2026, 250 game days, d = 22 s)
| | value |
|---|---|
| trades | 593 (2.4/day) |
| win rate | 99.2% (5 losses) |
| profit per share | +3.88¢ |
| P&L at $50/trade | +$540 (≈ $2/day) |
| Sharpe (daily × √200) | 4.93 |
| game-clustered t | 6.2 |
| without 10 best games | +$353 |
| at 1¢ / 2¢ slippage | +3.39¢ / +2.47¢ per share |
| compounding from $100 / $1k / $10k | +0.90% / 0.33% / 0.06% per game day (book-limited) |
| random-side placebo | −2.45¢/share |
| signal +120 s later | still +3.17¢/share (edge is a slow mispricing, not speed) |

At 35 s (ESPN feed) it is +3.03¢, Sharpe 5.6; at 5 s +3.15¢. Results by delay: `results/totals/by_delay_summary.csv`.

### Validation done
- Pre-registered spec and pass bar before any P&L; single run (run-once rule in SPEC §8).
- Data checks: total markets vs ESPN final totals 19,222/19,222; 1H totals 99.87%; fills recover 98.6% of Gamma volume.
- I (the coordinating session) recomputed the headline from `wf_trades_d22.csv`: 593 trades, +$539.8, +3.88¢, 99.2% win.
- Live cross-check: on the recorded night 2026-12-11 (`results/live/`, `results/nowcast/`), totals were positive with
  every trigger (Polymarket feed +4.0¢/share, true score +11.6¢), while spreads lost.

### Known caveats
- Not a pristine hypothesis: totals were chosen after seeing that spreads lost live and totals did better in earlier backtests.
  Only games after 2026-12-08 are truly unseen (1 game day: 3 trades, all wins).
- Thin margin: buys at ~0.96–0.98, so one loss costs ~30 wins. True win rate must stay ≳ 98.5%.
- Fill model assumes a limit order resting up to 20 s at our price; no queue or own-impact model.
- Capacity: median trade ~28 shares; profit ≈ $2/day at $50/trade; it cannot reach 20%/day.


### Fill check on the live order book (added after the user asked "will we get filled?")
The 14-month backtest only credits a fill when a real trade printed at <= our limit within 20 s (we take <= 50% of it):
that proves a seller existed at our price, not that we would have beaten the buyer who took it.
Direct check on the recorded night 2026-12-11 (real order books, signal = Polymarket sports-feed update, config C1
p_min 0.97 / edge 1c, totals + 1H totals, file `/home/user/nbadata/live/sports_trigger_signals.csv`, not in repo):
- 625 total markets signalled; in 97% of signals the best ask was above our limit (no trade).
- **55 market-sides had a resting ask <= our limit at the signal instant** (buy immediately as taker, no waiting);
  median size available ~200 shares (IQR 100-840), so a $50 order fits.
- All 55 won; avg ask 0.951; +4.5c/share after fees; +$111 for the night (11 games, ~4 h).
- This is MORE opportunity than the print-based backtest implies (~2.4/day), but it is one night, so treat it as a
  plausibility check. Still unknown: whether another bot takes the same ask in the milliseconds before us.
Implied live execution: when the feed updates, take any displayed ask <= limit immediately (taker); optionally also
rest a bid at the limit for up to 20 s.


### L2 (full order book) fill check — recorded night 2026-12-11
Book reconstructed from every CLOB websocket message (best ask matches the recorded top of book on all 55 signals).
For the 55 near-settled total signals with an ask <= limit at the Polymarket-feed signal time (`results/totals/l2_fill_check_2026-12-11.csv`):
- Still available (ask <= limit) after 50 ms: 100%; after 250 ms: 94.5%; after 1 s: 92.7%; after 5 s: 78%.
- How long the cheap ask stayed: median 16.6 s (p10 1.3 s, p25 4.3 s, p75 86 s).
- Size at the best ask at signal time: median 297 shares (p25 100); enough for a $50 order at the best level in 84% of cases;
  the rest fill across the next levels <= limit (full-depth fill sizes are in the CSV, `sh0`/`cost0`).
- So the race is not tight: at millisecond speed we would have been filled on essentially all 55; even 1 s late on ~93%.
Limits: one night, 9 games, all 55 won (no loss observed yet). The ask staying at the same price may be a refreshed order,
which is still fillable. Our own order would remove liquidity; at $50 per fill vs median ~300 shares at the best level this is small.


### Conservative live projection with our own buying modelled (L2, `src/totals/l2_projection.py`)
Assumption (user's instruction): every NBA game day looks like the recorded night 2026-12-11 (4.0 fillable bets per game).
Modelled: our order walks the real ask ladder (own price impact), book taken 250 ms after the signal (52/55 still fillable),
+0.5c per share, taker fee at the current sports rate 5% x p(1-p) per level, 5-share minimum, capital locked until the next
game day, real schedule Nov 2025-Dec 2026 (265 game days, 1,665 games), 300 Monte Carlo paths.
Win rates: 99.2% (backtest), **98.0% (conservative, headline)**, 97.0% (stress). Break-even = 96.0% (avg all-in cost 96.0c/share).
Correlated stress: a losing game loses ALL its bets.
- Depth <= our limit per bet: median ~$900 (p25 ~$235), far more than the trade-print backtest implied.
- Fixed $50 per bet: $1.57 / $0.99 / $0.50 profit per bet -> ~$40 / **~$25** / ~$12 per game day (`l2_projection_fixed50.csv`).
- Sizing rule required: cap total exposure per GAME (not per bet). Uncapped 10%-per-bet sizing is ruined by the correlated stress.
- With a 10%-of-bankroll per-game cap, correlated stress, 98% win (`l2_projection_compound_gamecap.csv`):
  $100 -> median $637 (+0.70%/game day, 5th pct $259, median max drawdown -24%);
  $1k -> median $5.6k (+0.65%/day, 5th pct $2.6k, max DD -24%, 95th pct -40%);
  $10k -> median $31k (+0.43%/day). At 97% win: +0.13 to +0.30%/day with a 7-23% chance of ending below the start.

### What is unknown until it trades live
1. Whether fills hold up beyond one recorded night (the L2 check above says the cheap asks usually stay for seconds).
2. Whether Polymarket's sports feed score is ever transiently wrong the way ESPN's was (wrong scores lose the whole stake).
3. Whether the mispricing persists now that fees are 5% on newer markets and more bots trade NBA.

### Suggested next step (needs the user's explicit OK: real money)
Live micro-test: $5 per trade, resting limit order at `p_side − edge`, triggered by Polymarket's sports WS
(`wss://sports-api.polymarket.com/ws`, see `src/live/recorder.py`), total + 1H total only, ~2 weeks / ~30 trades,
then compare live fill rate, fill price and win rate with `wf_trades_d22.csv`.

## 2. Reproduce
Data lives outside the repo in `/home/user/nbadata` (lost on container resets; rebuild from public APIs).
Pipeline in `src/totals/`: `enum_totals.py` → `build_markets.py` → `fetch_fills_totals.py` → `fetch_espn_lite.py` →
`pregame_lite.py` → `build_data.py` → `sims.py` → `report.py` / `write_report.py` / `make_chart.py` → `handcheck.py`.
Engine and fee/fill rules shared with `src/strat/` and `src/exec/`. Public endpoints only, User-Agent `research-client/1.0`, ≤ 4 concurrent.

## 3. Everything else that was tried (all failed — don't repeat without a new idea)
| study | folder | verdict |
|---|---|---|
| Lock harvest, all market types (spreads, totals, 1H, moneyline) | `results/strat`, `results/wf`, `results/exec` | Looked like Sharpe 5.7 at 1 s; collapses with realistic feed delay; spreads lose live |
| Live recording night 1 (feed lags, paper fills) | `results/live` | Book moves ~2 s after a play; Polymarket feed ~22 s, ESPN ~34 s |
| In-game middles | `results/middle` | Fails out of sample |
| Locked arbitrage scanner (all Polymarket, 4 h) | `results/arb` | ~$0/day; gone in < 1 s |
| Anchored ladder market making | `results/maker` | Break-even on held-out games; adversely selected |
| Score nowcast from order-book moves | `results/nowcast` | Real 18–34 s early detector, but loses money; even true-score oracle lost on spreads |

Polymarket execution facts (fees, tick, min size, platform delays, resolution): `results/exec/EXECUTION_FACTS.md`.
Dataset notes: `results/poly/REPORT.md`. Original pre-registration: `PREREG.md`.

### Re-check 2026-12-19 (after the soccer result was withdrawn)
- **38% of the backtest profit ($204 of $540) came from 29 fills below 90¢** on outcomes the model rated ≥97% (some at
  3.5–45¢). Live, a price that far below fair means the market (≈22 s ahead of our feed) disagrees — the exact situation
  where we would be wrong. **Use a floor: only buy at ≥ 90¢.** Safe version: 564 trades, 4 losses (99.3%), +$336
  (≈ $1.34 per game day at $50/trade), +2.2¢/share, Sharpe 6.0. Chart: `results/totals/NBA_TOTALS_EQUITY_SAFE.png`.
- **Live score feeds correct themselves.** On the recorded night the Polymarket sports feed removed points 24 times in
  13 games (5–12 s after showing them; ESPN live feed 5 times). 8 of those briefly pushed a total over a line. None had a
  cheap ask and all those Overs won anyway, but historical ESPN data is already corrected, so the backtest cannot see this.
  **Use a stability guard: act only on a score that has stood ≥ 15 s.**
- Soccer locks were withdrawn for the same hidden-reversal reason (VAR); NBA exact locks: 662/662 won in the tape check.
- The 5 backtest losses were all model near-locks (not exact locks); exact locks 28/28 won.
