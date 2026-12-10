# Deviations / clarifications relative to PREREG.md (written before any VAL number was looked at)

Dated 2026-12-10. DEV exploration had already been run when this file was written; VAL had not been touched.

1. **Signal time-to-live (TTL).** PREREG says "first real print at or after the signal". Taken literally this lets a signal fill
   on a print minutes later (or after the game ended, at a price from a different state). First DEV scans showed exactly that artefact
   (e.g. a signal fired at 0.98 model prob. filled 45 min later at 0.001). **Base rule: the fill print must occur within TTL = 20 s of the
   signal time (stress 5/10/60 s).** It is still "first print in our direction at/after the signal, at its printed price, only if <= limit"; it
   is simply dropped if that first print arrives after the TTL, or if its price is above the limit (no scanning for a later, cheaper print: `scan_s=0`).
2. **Strictly-after signal second.** Prints are timestamped to the second; a print in the same second as the signal could have happened
   before our order. We require `print_ts >= signal_ts + 1` (conservative; PREREG said "at or after").
3. **Limit price rule (not specified in PREREG).** limit = model probability of the side we buy minus `edge` (a price, in dollars). One model
   probability per (market, ESPN play); a signal fires at every play whose model prob. of one side is >= `p_min`.
4. **One position per market-side**: `max_fills = 1` (the first signal that fills ends it; stress: 3). The $50 cap is per such signal.
   A print can be used once (50 % of its size at most). No minimum order size is enforced (Polymarket's 5-share minimum would
   remove some tiny fills; fills < 5 shares are a small fraction of notional).
5. **Pre-buzzer vs post-buzzer.** Primary results exclude fills whose print time is >= the wallclock of the game's last ESPN play. They are
   reported separately (they are real prints, very profitable on DEV - stale maker quotes hit after the game ended - but crowded and
   leak-like; they are NOT part of any frozen number). For 1H markets "settled" happens at half time, trading after that point while the game is
   still on is counted as pre-buzzer (it is a genuine exactly-settled market and is flagged by `exact`).
6. **Fees.** DEV/VAL: flat 0.03 (PREREG base) with 0.05 as stress, as instructed, although DEV/VAL markets actually carried no fee fields.
   HOLD runner: each market's own `fee_rate` (NaN -> 0), exponent 1, plus flat 0.03 / 0.05 stress rows.
7. **Data-quality exclusions.** (a) Markets with null `yes_final` are excluded. (b) Games where the ESPN wallclock tip-off differs from the
   market `game_start_ts` by more than 1.5 h around the usual +0.19 h (15 games on DEV: ESPN wallclock shifted by a day, postponed games) are
   dropped because the clock alignment is not trustworthy. (c) Self-crossing rows (maker_id == taker_id) are dropped from the tape (none observed).
8. **Day / Sharpe definition.** Daily P&L is zero-filled over all game days (days with >= 1 resolved market with fills) in the split;
   Sharpe = mean/sd * sqrt(200). Game-clustered t uses the per-game P&L of games in which we traded (the t is therefore conditional on trading; zero-trade games are not added).
9. **Compounding simulation details.** capacity of a fill = 50 % of every print at <= limit on the same side within 10 s of the fill print
   (volume-weighted price); position stake = min(f * equity, cash, capacity $); positions settle (cash returns) 600 s after the game's last ESPN play; fee charged at purchase;
   daily growth = P&L of that game day / equity at start of the day; geometric mean over all game days. f is chosen on DEV (largest f <= 0.25
   with DEV max drawdown >= -25 % at $1k and >= -35 % at $100); the 0.25 cap is a tail-risk cap (one full-stake loss must not cost > 25 % of equity) because DEV contains too few losses to measure tail risk.
10. **Model p0 / pre_total** are the Elo-based stand-ins from the ESPN corpus, not Polymarket's pregame price (S4 market-anchored variant not adopted: the mid-range model-vs-market grid G3 showed no edge to anchor).
11. **Market types that exist only in HOLD** (quarters, team totals, steals, threes, blocks) are not developed or used. Player-prop markets are tested in DEV only for the model-free "already over the line" state (G6) and are not in any frozen config (priced at 0.99 within seconds; no edge after 1c).
