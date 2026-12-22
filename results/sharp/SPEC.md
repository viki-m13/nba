# SPEC - "Exchange anchor": trade Polymarket soccer against the Betfair Exchange price
Written 2026-12-22 before any P&L or price comparison was computed.

**Mechanism.** The exchange price of a match is set by far more money than Polymarket's. When Polymarket drifts from it, buy the cheap side
on Polymarket. All trades are on Polymarket; the exchange is only a reference.

**Data.** football-data.co.uk odds (Betfair Exchange `BFE*`; pre-closing = collected Friday/Tuesday afternoon, closing = `BFEC*`); Polymarket
taker trades (data-api) in match-winner (home/draw/away Yes markets) and total-goals 2.5 markets. Leagues: epl elc bun lal sea fl1 ere por tur
(both snapshots); arg bra mex mls (closing only). Missing BFE -> market average odds, flagged. Fair = 1/odds normalised to sum to 1.

**Windows.** `pre`: collection day (Fri for Fri-Mon games, Tue for Tue-Thu) 18:00 -> 24:00 UK time, capped at kickoff-5min. Reference is at least
~1 h old by then. `close`: kickoff-30min -> kickoff-1min with closing odds. CAUTION `close` is only approximately tradable: the exact closing time is
unknown and may be later than our fill (mild look-ahead). `pre` is the clean, primary test.

**Taker fill.** Each real taker print that bought the side we want at price q (Yes bought, or No sold) with fair - q - 0.5c - fee >= E.
We take 50% of the print, <= $CAP per side per game, >= 5 shares, cost q+0.5c, fee = rate*q*(1-q) with the rate = max(market rate, 3% from 2026-02-18, 5% from
2026-07-10). Both Yes and No of every outcome are candidates. Hold to settlement.
**Maker fill.** Rest a bid at floor(fair - E); filled only when a real print sells to a price strictly below it, 50% of that print, no fee, no slip.
**Grid.** E in {1,2,3,5}c x {taker,maker} x {pre,close} x {ML, total}. CAP $250 (also reported $50/$1000).

**Periods.** DEV = season 2025/26 (to 2026-06-30). TEST = season 2026/27 (from 2026-07-01), run ONCE after freezing one taker and one maker config from DEV.
**Stats** clustered by game. **Nulls:** (a) reference shifted to another random game of the same league (b) opposite side.
**Pass bar (TEST):** net >= +3c/share, t >= 2, positive at +1c extra cost, beats nulls, >= $30/day. Forecast check: exchange log loss vs Polymarket's own last price.

## Addendum A (2026-12-22, before any US-sport comparison was computed)
Same test on US-sport moneylines (cbb nhl mlb; nfl/cfb have games only in the TEST season so they are TEST-only, never used to choose settings) with DraftKings closing
moneyline (ESPN core API, vig removed proportionally) as reference, `close` window only (tip-30min -> tip-1min). Same grid, costs, split, nulls and pass bar.

## Addendum B (2026-12-22, after a DEV look at tur/ere/por/elc, TEST not opened)
A DEV run showed "edges" of 18-57c that came from games with no real exchange market (three-way book sums of 1.8-2.75). Rule added for DEV and TEST: a reference is used only
if its implied probabilities sum to 0.97-1.05. One further outlier (elc Oxford-Preston 2025-12-12 22h, $122k of prints during a book sweep) is genuine and stays in.
Nulls implemented: `--shuffle` (another game's reference), `--opp` (opposite side, +1c spread).
