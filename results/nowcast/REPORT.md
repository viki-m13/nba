# NBA score nowcast from the order book — report (paper/research only)

Data: one recorded night (2026-12-11 01:43–05:50 UTC), 13 games, 1,349 markets, all resolved.
DEV = 6 earliest tip-offs (nyk-cha, chi-orl, ind-was, det-phi, nop-bkn, cle-mia); HOLD = other 7, run once.
Pre-registration: SPEC.md (written before any P&L). Hand-checks: handchecks.md. Code: src/nowcast/.

## Summary
- **Speed: yes.** A basket shows in the total/spread/moneyline ladders ~2.1 s after the play. The nowcast
  flags it a median 18 s before Polymarket's sports WS and 34 s before ESPN (HOLD).
- **Accuracy: partial.** Detects 86% of 2-pt, 83% of 3-pt, 33% of free throws. At confidence ≥0.30:
  exact (team+points) precision 67%, recall 28%, 3.8 false alarms/h; at ≥0.45: 82% / 16%.
- **Money: no.** Both pre-registered configs lose on HOLD and fail the pass bar.
- **Why:** delaying the trade 2–10 s changes nothing and random times lose similarly, so fills are
  model-vs-ask disagreements, not stale quotes. Even an oracle (true score, exact state, +2.5 s) lost
  −1.1 ¢/share. Blow-out spread "locks" lost −32 ¢/share (57% win); totals were +1.6 ¢/share (95% win).
  A basket moves the implied final margin only ~1–2 pt, so information per event is small.

## HOLD results (fills at inference +50 ms vs recorded book, $50 cap, real fee, held to settlement)
| variant | fills | staked $ | win % | P&L $ | net ¢/share |
|---|---|---|---|---|---|
| Cfg1 d1.0_pt30 | 50 | 2,226 | 74.0 | −385.7 | −16.3 |
| Cfg2 d1.0_rb35 | 27 | 1,188 | 85.2 | −93.4 | −7.2 |
| Sports-WS trigger | 62 | 2,795 | 91.9 | −148.3 | −5.1 |
| Oracle (true state, wallclock+2.5 s) | 56 | 2,274 | 92.9 | −26.6 | −1.1 |
| Random time cfg1 / cfg2 (20 draws) | 44 / 58 | — | 86 / 87 | −185 / −204 | −6.9 / −6.5 |
| Speed placebo cfg1 +2 s / +10 s | 56 / 65 | — | 79 / 83 | −364 / −385 | −12.9 / −12.1 |

By type (cfg1): spread 28 fills −32.2 ¢/share; total 20 fills +1.6 ¢; 1H total 2 fills.
Placebos by type: sports-WS spread −8.5 ¢, total +4.0 ¢; oracle spread −12.4 ¢, total +11.6 ¢.
Game-bootstrap 80% interval: cfg1 [−22, −8] ¢, cfg2 [−25, +5] ¢. Worst game den-gsw.

## Caveats
One night, 7 held-out games, losses concentrated in two blow-out games. DEV games were recorded only from
~Q2/Q3. Fills assume the recorded book, no market impact. Disclosed pre-P&L deviations: candidates within
60 s of a recorder restart dropped; cfg2 chosen by the SPEC fallback rule; DEV vs HOLD random-placebo
time pools differ. Full per-game, per-type and accuracy tables are in the CSVs alongside.
