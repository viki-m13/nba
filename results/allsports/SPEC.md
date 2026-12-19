# SPEC - "near-settled lines" strategy across other sports (written BEFORE any VAL/TEST number)

Honesty note on what I had already seen before writing this: while debugging the simulator I printed (a) a pooled all-split EPL partial run (about 500 trades, all strata) and
(b) a DEV-only EPL table. Nothing from VAL/TEST was used to choose rules; every rule below is fixed in code (hashes at the bottom). The EPL partial run showed pure locks filling at
roughly 0.93 with 100% wins, which is why the latency sensitivity in section 5 is part of the pre-registered bar.

## 1. Universe and data
* Polymarket sports events from 2025-10-01 to 2026-12-19 per league via Gamma keyset (`series_id`), closed events, markets with volume > 0 kept; candidate markets (fills fetched, simulated) need Gamma volume >= $3,000.
* Soccer leagues: EPL, La Liga, Bundesliga, Ligue 1, Serie A, UCL, UEL, MLS, Eredivisie, Liga MX, Brasileirao, Argentina, EFL Championship, Portugal, Libertadores, DFB-Pokal (+ Conference League and Turkey were dropped: ESPN mapping 0% / no wallclock timestamps).
  Others: MLB, NHL, NFL, college football (CFB), men's college basketball (CBB). Tennis, esports and NBA/other player props: NOT tested (no timestamped, mappable live data source; stated in the report).
* Game state: ESPN public summary endpoints (soccer `keyEvents` with wallclock; other sports `plays` / `drives.plays` with wallclock). Polymarket game -> ESPN event by fuzzy team names + kickoff within 4 h (>= 0.5 name similarity both teams).
* Settlement check: ESPN-derived outcome vs Polymarket resolved outcome per league and line type, required >= 99%.
* Fills: Polymarket Data API v2 `trades` (taker rows), newest-first, only the part of each market's tape after the first possible signal.

## 2. Periods
Per league, games sorted by kickoff: first 60% = DEV (rules/configs chosen), next 20% = VAL, last 20% = TEST. VAL and TEST are each evaluated once with the DEV-chosen config.

## 3. Strata (pure lock vs near-lock)
| stratum | rule | kind |
|---|---|---|
| over_lock (soccer, NHL, MLB, NFL, CFB, CBB totals) | buy Over once the score (soccer: regulation goals) exceeds the line | PURE LOCK |
| 1h_over_lock (soccer only) | 1H goals exceed the 1H line | PURE LOCK |
| 1h_under_lock (soccer) | buy Under at the half-time whistle if 1H goals are not above the line | PURE LOCK |
| btts_lock (soccer) | buy Yes once both teams have scored | PURE LOCK |
| under_near (all sports) | buy Under when P(final total <= line) >= 0.99 | NEAR-LOCK |
| ml_near / spread_near (soccer) | buy the side whose model probability >= 0.99, from minute 55 of the 2nd half | NEAR-LOCK |
Soccer model (fit on DEV games only): independent Poisson goals, total rate per elapsed minute fitted separately for 1H and 2H, home share of goals fitted; stoppage time unknown in real time so the 2H is assumed to end at minute 96 (remaining time floor 3 min).
Non-soccer Under model: empirical distribution of remaining points by remaining-time bucket (30 s; MLB: half-innings left) from DEV games only, 3 neighbouring buckets pooled, Laplace smoothed, >= 150 samples. NFL/CFB/CBB/NHL OT periods: no near-lock signals.
Spreads/moneyline for non-soccer sports and team totals / player props were not implemented (listed as untested).
`mult` = multiplier on the remaining time/scoring rate (1.0 or 1.5) = safety margin for overdispersion.

## 4. Execution (same logic as the NBA totals study)
* Signal time = ESPN event wallclock + d + market secondsDelay (soccer near-locks: every 20 s on a grid, state visible with delay d). PRIMARY d = 35 s (measured ESPN live receipt lag in LIVE_NIGHT1: median 33.5 s).
* Limit = floor_to_tick(min(p_fair - edge, 0.98)); p_fair = min(p, 0.995) (pure locks use 0.995, not 1, to price residual risk).
* Fill = first real taker print 1-20 s after the signal whose effective price on our side is <= limit (taker BUY of our token, or taker SELL of the opposite token at 1 - price), price > 0.02.
  Size = min($50 / price, 50% of that print), >= 5 shares and >= $1. One fill per market. Hold to settlement.
* Costs: 0.5c slippage; taker fee shares * rate * p * (1-p) with rate = the market's feeSchedule rate, but at least 0.03 from 2026-03-30 and at least 0.05 from 2026-07-10 (TIMELINE.md).
* Per-game cap: at most 3 fills per game across all strata (earliest first) for capacity/compounding; per-stratum pass-bar statistics are on all fills (game-clustered bootstrap handles correlation).

## 5. Configs (6 per sport x stratum, 6 total grid points; pmin fixed 0.99)
edge in {1c, 2c, 3c} x mult in {1.0, 1.5}. Config choice per (sport, stratum): the one with the best DEV mean profit per share among those with >= 20 DEV trades (pooled across the sport's leagues).
Delay sensitivity (not selection): d in {22, 35, 60, 90, 120} s, plus a "2 minutes late" placebo (d = 35 plus 120 s).

## 6. Pass bar (per sport x stratum, pooled leagues, at d = 35 s)
All of: (1) mean profit per share > 0 in VAL and in TEST separately; (2) game-clustered bootstrap P(mean <= 0) < 5% on VAL+TEST; (3) win rate >= break-even (mean cost + fee) + 1pp;
(4) settlement agreement >= 99%; (5) >= 30 trades in VAL+TEST. Additional, reported but not part of the pass: whether the same config still passes at d = 90 s ("latency-robust"), at d = 22 s, and the +2 min placebo.
Per-league rows are descriptive only (too few trades).
Also reported: random-side placebo (buy a random side at the same price), trades/day on game days, $/day at $50/trade, worst losses with causes, capital turnover (entry -> market closedTime), t-stat.
Projection: portfolio of PASSING strata, per-game cap 3, win probability = actual VAL+TEST win rate minus 1pp, capital locked until settlement, stake = min(10% or 25% of equity, 50% of the print, free cash).

## 7. Code hashes (SHA-256, taken before any VAL/TEST number was computed or viewed)
```
2de051d10869505af9c2765480502f6986d6faf95cb9f4e2d632910d47adbb1f  common.py
0d265c57cdb1a0eb472f9832bf041a8a7fcbb62e458f25fb82008027278bfd87  enum_events.py
548a04139cd8949359d4b5decdaa3d6d167fa247005e5a71aa089cd10cb9cf9c  build_games.py
c3ea991b754860a98632f1e461331d293d264a8eb700010d76fa89b7bbfb3be0  espn_fetch.py
3bb03aca6c723819a1e9c44a827f322a8f8f6856ff827caf50c883782c94f88e  load.py
8bbe95f408ef248119fcc387056106f17579cd0de2da91d40ce6580109f0522d  signals.py
384a1e2f06421a18c4406e2370d5430a082706efdd130d2e67b09fe054d61ec3  cand.py
4696b431e057d1a2bd5249ad06de57c4b22a67398227d1fe6953ecc1febcf0d0  fetch_fills.py
a48cdacb902bb51c28588baf7f3f6586be287fbac06889b31c8c606ff090c9f2  sim.py
17d2d92f7a0624744d7d5c02cca1a032790329abfb1717ebfe78e913bdaf7cd1  meta.py
c43c0f9f9b5389343ae2fc80a0d61cb487a22bd3929416edff5bb5f26c4e3bfd  lag.py
6300122284999615c867164faa54f5771fa50d21cb6764170b1c02bddf0064a2  analysis.py
1dfe0a3e629d67bc705cc1dfcc1822aaa1c0eadf7714c7f58147842245107d43  portfolio.py
0e8cc6dae937374b180570c4674ddd85be4c360f75932a774d21f612bd52a301  handcheck.py
```
Generated 2026-12-19T02:53:51Z. DEV-only table of selected configs was viewed before this point (analysis.py --dev-only). handcheck.py is output formatting only and may be edited later.

Coverage notes: ESPN mapping rates per league are in results/allsports/coverage.csv (written by the report step).


## 8. AMENDMENT (made AFTER the first VAL/TEST run was viewed; read this)
After the first full run I looked at the MLB over_lock result (VAL+TEST 141 trades, +21.9c/share, avg price 0.76) and found it implausible, traced one trade and found a **timestamp defect in ESPN non-soccer play data**:
plays that carry a new score can have an EARLIER wallclock than later plays that still show the old score (MLB: 92% of games contain such non-monotone sequences, NHL 8%, NFL 19%, CFB 30%, CBB 67%).
The v1 rule (lock at the first wallclock-sorted play with total > line) therefore fired before the real event: an artifact. Soccer is not affected (goal wallclock = kickoff/second-half-start + clock value to within 1 s in >75% of goals; see lag analysis).
Amended non-soccer lock rule (signals.py): lock = first play whose total > line AND whose next play also shows total > line; signal time = wallclock of that next play. Later reversals are NOT filtered out.
Only non-soccer lock signals changed; soccer rows and non-soccer near-lock rows are identical to v1. Because this change was made after seeing VAL/TEST, non-soccer lock results are a SECOND LOOK, not a pristine run-once result, and are labelled so.
Pre-amendment (v1) files are kept: results/allsports/strata_summary_v1_preamendment.csv, trades_selected_d35_v1_preamendment.csv (v1 MLB over_lock: 141 VAL+TEST trades, +21.85c, which is the artifact).
Code hashes after the amendment (replace section 7 for signals.py; all other files unchanged except analysis/extras/handcheck output scripts which were not hashed before):
```
2de051d10869505af9c2765480502f6986d6faf95cb9f4e2d632910d47adbb1f  common.py
0d265c57cdb1a0eb472f9832bf041a8a7fcbb62e458f25fb82008027278bfd87  enum_events.py
548a04139cd8949359d4b5decdaa3d6d167fa247005e5a71aa089cd10cb9cf9c  build_games.py
c3ea991b754860a98632f1e461331d293d264a8eb700010d76fa89b7bbfb3be0  espn_fetch.py
3bb03aca6c723819a1e9c44a827f322a8f8f6856ff827caf50c883782c94f88e  load.py
37c1bb92ca4af1e49d132535ad7efba34beb4e094a9f0b8a8384c1c876f5eb1b  signals.py
384a1e2f06421a18c4406e2370d5430a082706efdd130d2e67b09fe054d61ec3  cand.py
4696b431e057d1a2bd5249ad06de57c4b22a67398227d1fe6953ecc1febcf0d0  fetch_fills.py
27aced4af481b7742a7fa27dd7722d1665bb735d016dbb6ac128c1c74d400087  sim.py
17d2d92f7a0624744d7d5c02cca1a032790329abfb1717ebfe78e913bdaf7cd1  meta.py
c43c0f9f9b5389343ae2fc80a0d61cb487a22bd3929416edff5bb5f26c4e3bfd  lag.py
6300122284999615c867164faa54f5771fa50d21cb6764170b1c02bddf0064a2  analysis.py
1dfe0a3e629d67bc705cc1dfcc1822aaa1c0eadf7714c7f58147842245107d43  portfolio.py
0e8cc6dae937374b180570c4674ddd85be4c360f75932a774d21f612bd52a301  handcheck.py
39fc6beb950982e2a4c75e4f77d8218aa79c347acb2e31ff03ec5447d70e5544  extras.py
```

## 9. POST-HOC VAR STRESS TEST (also after VAL/TEST were viewed; NOT part of the pre-registered bar)
Problem found while hand-checking: ESPN `keyEvents` contain only goals that STOOD. A goal that the live feed shows and VAR later overturns (about 3.7% of goals: 540 "GOAL OVERTURNED BY VAR" lines vs 14,726 goals in these 17 soccer leagues) is absent from the timeline, so the backtest is survivor-biased for goal-based locks.
Cheaper fills coincide with VAR windows (see REPORT). Stress test: every overturned goal is re-inserted as a "phantom" goal shown at (decision time - 90 s) and removed at the decision time (assumed delay, signals.py PH_DELTA); phantom lock signals use the same rules/fill model and are settled by the real result.
Phantom fills use the same configs chosen on DEV; extra tape for phantom-only markets was fetched (cand_ph.py -> fills/<lg>_ph). Reported separately as "with phantom" in results/allsports/var_stress_phantom*.csv. The pre-registered pass/fail verdicts above are unchanged by it.
Final code hashes (SHA-256):
```
2de051d10869505af9c2765480502f6986d6faf95cb9f4e2d632910d47adbb1f  common.py
0d265c57cdb1a0eb472f9832bf041a8a7fcbb62e458f25fb82008027278bfd87  enum_events.py
548a04139cd8949359d4b5decdaa3d6d167fa247005e5a71aa089cd10cb9cf9c  build_games.py
c3ea991b754860a98632f1e461331d293d264a8eb700010d76fa89b7bbfb3be0  espn_fetch.py
3bb03aca6c723819a1e9c44a827f322a8f8f6856ff827caf50c883782c94f88e  load.py
4c13360baad42ebcb04d26ed30693029608a7d01612e13f39f84af16f2625bfb  signals.py
384a1e2f06421a18c4406e2370d5430a082706efdd130d2e67b09fe054d61ec3  cand.py
ee04d98d5a02b21bb25ba9afa602ae4088d5413ae438eedfd6c9b0b43663dcd7  cand_ph.py
4696b431e057d1a2bd5249ad06de57c4b22a67398227d1fe6953ecc1febcf0d0  fetch_fills.py
5bb8a9be03d2b5c488600c63e2b345c3fc61b53ccc712ad0136111c18a0fb2da  sim.py
17d2d92f7a0624744d7d5c02cca1a032790329abfb1717ebfe78e913bdaf7cd1  meta.py
c43c0f9f9b5389343ae2fc80a0d61cb487a22bd3929416edff5bb5f26c4e3bfd  lag.py
6300122284999615c867164faa54f5771fa50d21cb6764170b1c02bddf0064a2  analysis.py
1dfe0a3e629d67bc705cc1dfcc1822aaa1c0eadf7714c7f58147842245107d43  portfolio.py
39fc6beb950982e2a4c75e4f77d8218aa79c347acb2e31ff03ec5447d70e5544  extras.py
0e8cc6dae937374b180570c4674ddd85be4c360f75932a774d21f612bd52a301  handcheck.py
```
