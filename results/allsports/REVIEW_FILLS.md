# Review of soccer "lock" fills (2026-12-19) — soccer result WITHDRAWN

Question: could we really have bought soccer "already decided" bets at ~93¢, and why would nobody else take them?

## Findings
1. **Not stale leftovers — just the going price.** Median price on our side 60 s before our fill: 94¢; our fill: 93¢;
   pre-goal price: 61¢. The market reprices within seconds of a goal, then sits at ~93–95¢ for about a minute and
   only then drifts to 96–97¢+ (median first print ≥97¢ is 41 s after ESPN's goal time; 90th pct 102 s).
2. **That ~6¢ gap is the market pricing VAR (video review).** ESPN's historical timelines drop goals that were later
   disallowed, so the backtest only ever saw goals that stood → 100% wins by construction (survivorship bias).
3. **Direct measurement from the tape** (soccer total-goals Over markets, all splits; `review_soccer_jumps.csv`):
   sustained jumps of the Over price from ≤70¢ to ≥90¢ (≥3 prints over ≥30 s):
   - 120 matched a real ESPN goal that crossed the line (Over won every time);
   - **53 had no ESPN goal and Over lost** — goals shown, then disallowed (~30% of such jumps; likely overstated
     because the jump filter misses some real goals in thin markets, but large either way).
   - Cheap offers were **more** available on the disallowed goals (58% fillable 30–60 s after, at ~93¢) than on
     real ones (32%, at ~91.5¢): sellers who know a VAR check is coming sell to anyone buying.
   - Rough live EV per 100 shown goals: +~3 units on real goals vs −~28 units on disallowed ones → strongly negative.
     Even if the disallowed share is 3× overstated, still negative.
4. **Waiting for VAR to finish removes the trades.** Same rules, entering later (VAL+TEST, lock strata, edge 1¢):
   35 s → 849 trades; 2 min → 50 trades; 4 min → 3 trades (median ~$10–26 available). After review, nobody sells cheap.

**Verdict: soccer decided-outcome harvesting is NOT a real edge.** The earlier VAR stress test (assumed 3.7% of
goals overturned, hidden from ESPN) badly underestimated how often cheap offers coincide with goals that get disallowed.

## NBA totals: same check, no such problem
NBA Over markets, sustained jumps to ≥95¢ (871): 662 coincided with ESPN showing the total over the line — **all 662
won**; 180 more were late near-locks that also won; 29 near-locks lost (no line crossing, so the lock rule never
triggers on them). Basketball has no VAR-style removal of counted points at scale, and the NBA rule was also checked
against a real recorded order book (55 live fills, all won). NBA's remaining risks are fill competition and small size,
not hidden reversals. Still unproven live.

Scripts: `src/allsports/review/{lookahead.py,phantom2.py,nba_phantom.py}` (written for a scratch dir; adjust paths).
