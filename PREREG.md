# NBA × Polymarket — pre-registration (written 2026-12-09, before any NBA market statistic was computed)

## Goal
A trading model for Polymarket NBA markets with an out-of-sample **annualised Sharpe ≥ 5** on real
printed fills, after fees. Polymarket is the only trading venue. External *information* sources allowed:
ESPN play-by-play / box scores (public game state), nothing from sportsbooks.

## Core thesis (why an edge should exist)
QUAKE is the only strategy in this project that survived out-of-sample. Its mechanism: a cumulative,
publicly observable **count** crosses market thresholds, the market is slow to reprice buckets that are
already decided or nearly decided, and buying those near-certain outcomes pays a small amount very
reliably. QUAKE was capped by frequency (≈12 trades/month).

An NBA game is the same object at ~1,300 games/season, every night:
- **totals** are a running count (points) crossing ladder lines;
- **player props** are running counts (points / rebounds / assists) crossing lines;
- **moneylines / spreads** become near-decided late (lead L with T seconds left);
- **first-half / quarter markets** become exactly settled at the buzzer while still trading.
Each game produces several such "state-settled" or near-settled moments across many correlated ladders.
Hypothesis H0: in-game Polymarket NBA prices of near-decided outcomes sit measurably below their true
probability for long enough (≥15 s) to be bought with taker orders at printed prices, net of fees.

## Candidate strategy families (all evaluated with the same fill model)
- **S1 Lock harvest (moneyline / spread / total / 1H / props):** buy the side with model probability
  p ≥ p_min when a real print shows it available at ≤ p − edge_min. Includes exactly-settled states
  (total already past the line, player already over, half finished) with p = 1.
- **S2 Cross-ladder coherence:** one game-state model gives the full distribution of final margin and
  final total; ML, every spread rung and every total rung must agree with it. Trade the rung that is
  most out of line with the model (and with its neighbours) — alternates are thinner and reprice later.
- **S3 Garbage-time props:** blowout + late → starters sit; props near their line become near-certain
  unders. Model uses margin and time to project remaining minutes.
- **S4 Market-anchored in-game fair value:** pregame Polymarket price as the prior (p0) + game state →
  fair value; trade large in-game deviations. (Weakest prior: "fade the jump" SSL failed before.)
Combinations of these are allowed; they are chosen on DEV only.

## Data and splits (by game date, US)
- Model fitting (game-state models only, no prices): ESPN seasons 2019-20 … 2024-25.
- **DEV** 2025-10-21 … 2025-12-31 — free exploration, all tuning.
- **VAL** 2026-01-01 … 2026-02-28 — weed out only; at most 3 configurations go in, no re-tuning after.
- **HOLD** 2026-03-01 … 2026-12-08 (rest of 2025-26 regular season, play-in, playoffs, and 2026-27 to
  date) — run **once**, after a frozen spec with sha256 of spec + code is committed.
  No price-vs-outcome statistic is computed on HOLD before that run.

## Fill model (honest taker)
- Signal time = ESPN play wallclock (1 s precision) + reaction delay **d = 15 s** (stress 5, 30, 60 s).
- Fill = first real print at or after signal time, in the direction we would trade (a taker buying the
  token we buy), at its printed price, only if price ≤ our limit; size ≤ 50 % of that print; per-signal
  cap $50 (stress $10 / $200). Self-crossing / wash rows excluded as in prior work.
- Fee per share = 0.03 · p · (1 − p) (sports) — stress 0.05; plus slippage stress +1¢ and +2¢ per share.
- Hold to resolution (no exits) unless a family explicitly defines exits, in which case exits are also
  filled on real prints with the same rules.

## Statistics and pass bar (HOLD)
- Daily P&L series over game days; **Sharpe = mean/sd × √(game days per year, fixed at 200)**; also
  report × √252 and × √365 for transparency. Primary pass: **Sharpe ≥ 5**; a "works but below target"
  verdict for 3 ≤ Sharpe < 5.
- Also required: game-clustered t ≥ 3; mean ≥ +0.5¢/share net of fees AND still positive with +1¢
  slippage; positive without its 10 best games; positive at d = 30 s; beats (a) random-side placebo on
  the same signals and (b) a "buy any ≥ p_min favourite at market" placebo without the model.
- Report: trades/day, $ per day at the cap, max drawdown, worst game, longest losing streak, capacity
  curve, per-family and per-market-type breakdown, monthly table.

## Honesty rules
- Every number is computed from real prints; hand-check 3 trades per family against raw rows.
- Any deviation from this document is written in DEVIATIONS.md with date and reason, before results.

## Addendum 2026-12-09 (before any market statistic): compounding target
The user added a target of **≥ 20 % average daily bankroll growth**. It will be reported on HOLD with a
capacity-aware compounding simulation: start bankrolls $100 / $1,000 / $10,000; each signal stakes
min(f · bankroll, the real printed size available at ≤ limit, ≤ 50 % of each print); f chosen on DEV/VAL
only; result = geometric mean daily growth over HOLD game days, plus the bankroll at which order-book
capacity, not the edge, becomes the limit. 20 %/day compounds to ×38 per 20 game days, so it is checked
against real book depth, not assumed.
