# SPEC_P1 -- anchored ladder maker, Phase 1 (pre-registered BEFORE any P&L was computed)

Data: night 2026-12-11 recording (13 games, 1,349 markets, all resolved). Paper/research only. Written after (a) parsing the raw CLOB stream into
event arrays, (b) descriptive-only looks (trade counts, spreads, book reconstruction) -- no strategy P&L existed at this point.
Descriptives seen: only 35,309 taker prints in 13 games (16.2k moneyline, 10.0k total, 7.9k spread, 1.1k 1H); median print 31 shares; median alt-rung spread 3-4 c (tick 0.01 or 0.001).

## Split
Dev = the 6 games that tip off first (tonight.json order = tip-off order): idx 0-5 (nyk-cha, chi-orl, ind-was, det-phi, nop-bkn, cle-mia).
Held-out = idx 6-12 (tor-mil, por-dal, okc-phx, den-gsw, uta-lal, min-sac, hou-lac). Held-out is run ONCE with <=2 configs chosen on dev.

## Strategy ("anchored ladder maker")
Families (per game): F0 full-game margin (moneyline + spreads), F1 full-game total, F2 1H margin (1H ML + 1H spreads), F3 1H total.
Orientation d = +1 if the YES token wins when (home margin | total) is larger, -1 otherwise (YES team away).
1. Mid of a market = mid of the YES-token top of book, valid only if two-sided and spread <= 6 c (w_max).
2. Anchor of a family = the market with valid tight (<=3 c) book whose mid is closest to 0.5; re-checked every 30 s, switches only if the challenger is >0.05 closer to 0.5 (hysteresis).
   Anchors (and only anchors) are never quoted. Every other market of the family is a "rung".
3. Location index zeta_F(t) (a path): every time the anchor's mid changes, zeta += d_A * (probit(mid_new) - probit(mid_old)) (probit clipped to mid in [0.02,0.98]); switches of anchor add nothing (continuous).
   Normal-location-shift ladder model => a rung's probit moves by d_r * (change of zeta) when the underlying margin/total moves; no scale parameter needed.
4. Per rung r keep pending correction pi_r (probit units, YES-token frame): on every zeta change pi_r += d_r*dzeta; when the rung's own valid mid changes, pi_r -= (probit change of the rung's mid) (rung catching up);
   pi_r decays toward 0 with half-life 30 s. Fair(YES_r) = Phi(probit(mid_r) + pi_r); Fair(NO_r) = 1 - Fair(YES_r). (Whole-ladder consistency: every rung's fair is moved by the same anchor path.)
5. Quote rule, per token T of a rung (bids only; our YES-bid and NO-bid are the two sides of the market), size 10 shares, one resting order per token:
   limit = floor_to_tick(Fair(T) - margin). Quote only if Fair(T) in [0.10, 0.90], rung mid valid, quoting window open, limit >= best_bid(T) (we at least join the best bid) and best_bid(T) exists.
   placement=join: price = best_bid; placement=improve: price = min(best_bid + 1 tick, limit, best_ask - 1 tick) (>= best_bid).
   Cancel (the "threatened side" cancel): if resting price > floor_to_tick(Fair(T) - 0) i.e. our bid is above anchor-adjusted fair => cancel at once; also cancel when the token fails the quote conditions.
   Re-place when desired price > resting price (chase up) -> queue position lost. An anchor move therefore pulls only the bids whose token's fair fell (the other side of the market stays).
6. Inventory: net market exposure E = shares(YES)-shares(NO); quote token only if the fill of one more order keeps the exposure of that direction <= Emax; per game stop quoting when filled cost >= $400.
7. Quoting window per game: from max(recording start + 60 s, scheduled tip-off + 120 s) until the family anchor mid leaves [0.02,0.98] or data ends. No flattening: every fill is held to settlement (real resolutions, token payoff yes_final or 1-yes_final).
8. Fills = honest model: decisions evaluated after all events with the same receive ms (dirty batch); action (place/cancel) takes effect at t + L (L=50 ms headline; 10 ms and 200 ms reported).
   Events with receive time <= effect time (ties go to the event) act on the old order => prints before the cancel takes effect fill us.
   Place: price >= best_ask at effect time => rejected (post-only). Queue ahead = displayed size at that price at effect time if price <= best_bid, 0 if we improve above best_bid (first in queue). Join => behind ALL displayed size.
   Prints are canonicalised to the YES frame (print on token X: SELL px = taker hits bids of X at px; BUY px = taker lifts asks of X at px; hits on the NO-token bid at b are the YES asks at 1-b; the book is mirrored). 
   A print at our price: first reduces queue ahead (cancellations ahead never credited); excess fills us. A print strictly through our price fills us. Fill size = min(remaining, available); available = print size (variant A) or 0.5*print size (variant B, **headline**).
   Maker fee = 0. Rebate variant: 15% of the taker fee 0.05*p*(1-p) on the shares we make (documented sports rebate, upper bound).
9. Placebos (same rules): (a) anchor information delayed by 2 s / 10 s (cancel trigger delayed), (b) no anchor information (pi=0: fair = own mid), (c) random-time quoting: active only in random 50% of 60 s blocks (5 seeds, mean).

## Grid (12 configs; everything else fixed)
margin m in {0.005, 0.01, 0.02} x placement in {join, improve} x Emax in {40, 120} shares.

## Metrics
P&L ($) by game and market type, c/share, $/hour of live game (live hours = observed overlap of recording with ESPN play span), per-game Sharpe proxy (mean/std of game P&L, n small), worst game, P&L without best 2 games,
capital tied up (max & time-avg filled cost outstanding), fills/shares, markout of fill vs rung mid (+10 s, +60 s) and vs the fair we used at fill time.

## Selection and pass bar
Choose on dev: top-2 configs by dev $ P&L (headline fill model B, rebate 0, L=50 ms) with >= 200 filled shares on dev. Run these two ONCE on held-out.
PASS to Phase 2 iff primary (top-1) config has held-out P&L > 0 (fill model B, rebate 0, strict join queue, L=50 ms) AND the 10 s-delayed placebo of that config is clearly worse:
c/share at least 0.5 c lower AND $ P&L lower. Otherwise Phase 1 FAILS and Phase 2 is not run. Verdict is reported honestly whatever the outcome.
