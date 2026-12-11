# SPEC (pre-registered before any trade P&L was computed)

Paper/research only. Data: 2026-12-11 01:43-05:50 UTC recording (`/home/user/nbadata/live`), 13 games, 1,349 markets, all resolved.
Code: `src/nowcast/`. Written after exploratory *inference-only* work on the 6 DEV games (centre estimator, detector, classifier features); **no fill or P&L had been computed when this file was written.**

## 0. Split
* DEV = the 6 games that tipped off first (scheduled start 00:00-00:30 UTC): nyk-cha, chi-orl, ind-was, det-phi, nop-bkn, cle-mia.
  (Caveat: recording began 01:43, so DEV games are covered from late Q2/Q3 onward only; HOLD games are covered more fully.)
* HOLD = the other 7 (tor-mil, por-dal, okc-phx, den-gsw, uta-lal, min-sac, hou-lac). Nothing is fit, tuned or selected on HOLD. HOLD series are not looked at until the DEV selection is frozen. The (at most 2) chosen configs are run **once**.

## 1. Inference ("ladder nowcast")
1. Rung probabilities: each full-game total / spread / moneyline YES token mid ((bid+ask)/2, both sides present, spread <= 6c) converted to P(stat > thr) (total: stat = points; margin = home-away; away-YES spreads/ML flipped). Forward-filled <= 30 s. 100 ms grid.
2. Per family F in {total T, margin M}: probit-WLS across all rungs with 0.08 < p < 0.92 (z = Phi^-1(p) = a + b*thr, weights phi(z)^2) -> implied centre mu_F (=-a/b) and sigma (=-1/b). Needs >= 3 rungs, b < 0.
3. Deviation d_F(t) = mu_F(t) - median(mu_F over [t-8 s, t-3 s]).  Breadth features: number of in-band rungs whose p rose / fell by >= 1c over the last 4 s.
4. Candidate event: first grid time c with max(|d_M|, 1.5|d_T|) >= 0.5 points; re-arm after >= 4 s and the statistic < 0.25.
5. Classifier at decision time T_inf = c + delta, delta in {0.3 s, 1.0 s} (features measured at c + delta, baseline frozen at c): hierarchical logistic regressions (L2, C=1): P(scoring event), P(home | scoring) from d_M sign/size, P(points = 1/2/3 | scoring). Class posterior = product. Trained on DEV candidates labelled by one-to-one matching with ESPN scoring plays (book move expected c - wc in [-3, +14] s, nominal +2.2 s); non-matched candidates = "none". DEV evaluation/selection uses leave-one-game-out predictions; the HOLD run uses the model fitted on all 6 DEV games.
6. State estimate at T_inf: latest feed observation among {ESPN plays (real time e0 = play wallclock), sports WS (e0 = recv - 22 s)} received by T_inf (score, period, clock). Clock extrapolated as clock0 - 0.25*(T_inf - e0) (conservative: rho = 0.25 vs measured median 0.6 / 25th pct ~0.1-0.3; floor 1 s; never crosses period end). Score = feed score + points of earlier inferred events (class argmax, posterior >= 0.3) whose estimated real time (c - 2.5 s) is later than e0. Team fouls / 6-min scoring pace from the latest ESPN play already received (recv <= T_inf), pace + inferred points. Possession neutral, free-throws-owed 0, 1H-done flags **only** from feeds (never inferred).
7. Model probability p for every market of the game from the frozen game-state models (`src/espn/params`, via `strat/states.build_panel`), exactly as the frozen C1 rule used last night.

## 2. Trade rule (frozen C1 lock harvest, unchanged)
Types total, spread, 1h_moneyline, 1h_spread, 1h_total (no full-game ML). Buy side with p >= 0.97 when ask <= limit = min(p - 0.01, 0.99). Two inference modes:
* **point**: p from the single most-likely state (argmax class) given posterior conf >= theta.
* **robust**: p = min over {no event} and every class with posterior >= 10 % (so the lock must hold whatever the unknown event was); trigger needs P(scoring) >= theta.

## 3. Config grid (8, fixed in advance)
delta in {0.3 s, 1.0 s} x {point conf>=0.30, point conf>=0.45, robust P(score)>=0.35, robust P(score)>=0.50}.
Selection on DEV (leave-one-game-out classifier): config with best net cents/share among those with >= 15 fills = config 1; best config of the *other* mode with >= 15 fills = config 2 (if none qualifies, the two with most fills). HOLD runs those <= 2 configs once.

## 4. Fills (honest)
Taker at the recorded book at T_inf + 50 ms (also +10 ms, +200 ms). Ladder levels reconstructed from the raw CLOB WS messages (full depth); only size displayed at price <= limit; walk levels up to $50 notional; tick-rounded limit; >= 5 shares; real per-market taker fee `fee_rate * p * (1-p)` per share (rate in `tonight.json`, 0.05 for these markets; market delay 0 s); one fill per market-side per signal, cumulative exposure per market-side capped at $50; held to real settlement (Gamma outcomes). Wrong inferences simply produce the losses they produce. Fills whose state used a feed score that differs from the final corrected ESPN score at that time are flagged ("feed_wrong"); results shown with and without them.

## 5. Placebos
(a) same rule triggered at the sports-WS receive time (+50 ms), exact feed state (replicates last night); (b) random times: every decision time shifted by a random offset in +-[30 s, 300 s], state = feed + earlier inferred events, no new event (20 draws); (c) speed: inference time + 2 s and + 10 s; (d) oracle upper bound: true ESPN scoring play, exact state, trigger at wallclock + 2.5 s (what perfect inference would give).

## 6. Metrics
Inference: detection rate of ESPN scoring plays (by points), false-positive rate (candidates per hour / not matched), team and points accuracy, lead vs sports-WS receive and ESPN receive, by confidence bucket. Trading: fills, $, avg price, win rate, P&L, net cents/share, per game, per market type, Sharpe proxy over games (mean/sd of per-game P&L; n=13 games so only indicative), worst game, result without best 2 games, 3 end-to-end hand-checks.

## 7. Pass bar (HOLD, chosen configs)
All of: (1) >= 30 fills; (2) net >= +1.0 c/share; (3) game-bootstrap 80 % interval lower bound > 0; (4) still > 0 without the best 2 games; (5) beats the random-time placebo by >= 1 c/share and the +10 s placebo; (6) positive with feed_wrong fills excluded. Otherwise the verdict is "does not beat the feeds economically".
