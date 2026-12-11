# Anchored ladder maker -- Phase 1 report (one night, 13 games, paper only)

## Plain-language summary
**Verdict: Phase 1 FAILS the pre-registered pass bar; Phase 2 was NOT run.** The held-out P&L of the primary config is -$1.39 (-0.02 c/share) on 5,592 shares in 7 games with rebate = 0, strict join-queue and 50 ms latency. The point estimate is zero, but the uncertainty is huge (game-cluster bootstrap 95% CI for the total: -$353 .. +$301).
The one thing that did show up clearly is that speed matters: the same strategy with the anchor information delayed by 10 s loses $211 (-3.7 c/share), by 2 s loses $202, and with no anchor information at all loses $346. So the anchor lead is worth roughly 4-6 c/share of avoided adverse selection, but that only brings the strategy back to about break-even, not to profit.
The lower-variance diagnostic agrees: the mid-price markout of our fills 60 s later is -0.93 c/share (CI -1.53 .. -0.43) for the primary config, i.e. we are still adversely selected on average. Dev-set profits (+$245, +5.2 c/share) did not carry over; random-time quoting on dev earned a similar +$186 (+5.7 c/share), so the dev result was regime/luck, not skill.
What limits it: (1) only ~19k taker prints on the alt rungs all night (median 31 shares), so volume is thin; (2) 74-83% of our fills are sweeps that go through our price, which is the adverse-selection type; (3) a $400/game inventory cap (hold to settlement) is hit in 11 of 13 games after 17-51 minutes, so deployment, not game-hours, is the binding quantity; (4) single-night outcome noise: per-game P&L sd ~ $65 on $400 deployed.

## Headline table (primary = config A: margin 0.5 c, improve one tick, Emax 120; secondary B: margin 1 c). Fill model B (50% print cap, strict queue), maker fee 0, L = 50 ms
| split | cfg | fills | shares | P&L $ | c/share | P&L with documented rebate (upper bound) | $/live game-hr | Sharpe proxy (per game) | worst game | P&L ex best 2 | capital/game (max, $) | 60 s markout c/sh |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| dev (6 g) | A | 698 | 4,686 | +245.2 | +5.23 | +252 | +43.8 | 0.62 | -18.0 | +3.5 | ~405 | -1.98 |
| **held-out (7 g)** | **A** | 801 | 5,592 | **-1.39** | -0.02 | +7.79 | -0.09 (15.4 h) | -0.00 | -116.9 | -119.3 | 404 | -0.93 |
| held-out (7 g) | B | 806 | 5,559 | +31.68 | +0.57 | +40.79 | +2.06 | +0.07 | -110.0 | -129.1 | 407 | -1.13 |

Held-out placebos / sensitivities (P&L $, c/share), A | B:
- 100% print cap (variant A): -1.7 | +32.7 (no change; most fills are not size-limited).
- Latency 10 ms: +11.1 | +49.5; 200 ms: -3.2 | -14.5 (speed beyond ~200 ms is not the issue; seconds are).
- Anchor info delayed 2 s: -201.8 | -125.8; delayed 10 s: **-211.4 (-3.74 c/sh) | -239.1 (-4.25 c/sh)** => clearly worse than primary: pass-bar condition (b) met.
- No anchor information (fair = own mid): -345.9 | -283.7.
- Random-time quoting (5 seeds, 50% of 60 s blocks): mean +24.4 (sd 39) | +8.0 (sd 47); same sign/size as the headline, i.e. timing of quoting by itself carries no edge.
Dev-set per-game and per-type tables, and all 12 grid configs: `p1_dev_grid.csv`, `p1_dev_placebos.csv`, `p1_summary.csv`, `p1_per_game_*.csv`, `p1_fills_headline.csv` (every fill with queue ahead, through flag, markouts), `p1_heldout_bootstrap.csv`, `p1_cap_timing.csv`, `handchecks.md`.

## What was built (code in src/maker/)
`prep.py` + `build_games.py` (120.3M CLOB events and 35.3k prints -> per-game arrays), `sim.py` (numba event simulator: full book reconstruction, anchor designation, ladder-consistent fair value, order/cancel queue with latency, honest queue/print fill model), `grid.py`, `final_run.py`, `analyze_p1.py`, `analysis_extra.py`, `markout.py`, `handcheck.py`.
Design in one paragraph (details in `SPEC_P1.md`): per game, 4 ladders (full margin, full total, 1H margin, 1H total). The anchor of a ladder is the tight-spread market closest to 50% (hysteresis); its probit moves build a location path; every rung's fair value = own mid shifted by the anchor's probit move that the rung has not yet absorbed (normal-location-shift ladder model, no scale parameter, 30 s decay). We bid (both YES and NO token of each rung) at fair - margin, joining or improving the best bid by one tick, 10 shares/order, and cancel only the bids whose token's fair fell below the bid (the side the anchor move threatens), 50 ms after the triggering message. Everything held to settlement at real resolutions.

## Honest fill model implemented
Action effective at trigger recv time + L. Events at times <= effect time act on the old order (prints before the cancel DO fill us). Join = behind the full displayed size at arrival; improve = first in queue. Cancellations ahead of us are never credited. Prints are mapped to the YES frame (taker BUY on NO at q = taker SELL YES at 1-q). Print at our price: consumes queue then fills us; print through our price fills us up to min(remaining, 50% of print size) (headline) or 100% (variant). Post-only rejection if price >= best ask at arrival. Maker fee 0; rebate = 15% x 0.05 x p(1-p) per share as an upper-bound add-on.
Hand-checked three fills end to end (queue joined and consumed in two prints; improved first-in-queue fill by a through-print; at-level fill after a 719-share queue) against an independent replay of the raw messages: `handchecks.md`. All three match to the cent.

## Caveats / deviations (disclosed)
- Verdict rests on one night; per-game P&L noise ($65 sd) swamps any edge below ~1.5 c/share. "No edge" here means "no demonstrated edge and a negative markout", not "proven zero".
- Per-game inventory cap $400 binds early; P&L per live hour is therefore not a steady-state rate. Capital tied up is the cap (max $404-417/game).
- The spec let the moneyline be quoted when it is not the current anchor; ML fills are ~11-18% of shares (held-out A: -$24, B: +$57). Totals lost money held-out (A -$124, B -$151), spreads/1H gained; those splits are post-hoc and not used for any decision.
- The held-out games were simulated in the same job as dev (one run, chosen configs only; no re-tuning). The top-2 dev configs were exactly those in the spec rule (m0.005 improve E120, m0.01 improve E120). Dev games 0-3 tipped off 100 min before the recording started, so dev covers only late game.
- Recv-time latency model: our 50 ms starts at the recorder's receive time, which already includes one network leg; a real client's total reaction would be larger. The 200 ms row bounds this (no big change).
- Our orders do not move the recorded book (no market impact), and through-print fills use print size as the capacity bound; both are optimistic. Phase 2 (historical, print-only) was not run because it can only be weaker than this book-aware test.
