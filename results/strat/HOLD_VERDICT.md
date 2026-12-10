# NBA lock-harvest strategy — HOLD verdict (2026-12-10)

Frozen spec committed at `28987a7` before HOLD was loaded; `run_hold.py --confirm-hold` run once (hash check OK, 19 files + spec).
HOLD = game dates 2026-03-01..2026-12-08: 831 games, 151 game days, 36,064 markets, 13.1M fills, each market's own fee_rate.

## Result: FAILS the Sharpe-5 target and the 20 %/day target

| config | trades | trades/day | ¢/share | win | Sharpe √200 | game t | $/day @ $50 |
|---|---|---|---|---|---|---|---|
| C1 lock, spreads/totals/1H | 3,130 | 20.7 | +3.0 | 97.3% | **3.36** | 3.06 | $9.6 |
| C2 lock, incl. moneyline | 3,275 | 21.7 | +2.8 | 94.5% | 2.94 | 2.64 | $10.8 |
| C3 exact-settled only | 271 | 1.8 | +14.5 | 98.2% | 2.51 | 2.20 | $3.5 |

DEV → VAL → HOLD Sharpe (C1): 11.5 → 7.5 → 3.4.
Compounding at frozen f = 0.25: **2.6 %/day at $100**, 1.3 % at $1k, 0.4 % at $10k (max DD −37 % at $100); book capacity binds
on 94–100 % of stakes; profit saturates near $55–60/day regardless of bankroll.

## Independent checks (by the main session, after the run)
- **Concentration in odd prints.** 146 of C1's 3,130 fills were at ≤ 0.85 and produced $858 of the $1,452 P&L; the top 10 of them
  ($559) include 1¢ prints on already-settled outcomes (e.g. `nba-hou-sas-2026-10-23-1h-spread-away-0pt5` bought at $0.01, won $200).
  These are real tape prints but are fat-finger / stale-order events whose capacity and repeatability are doubtful.
  - Excluding prints ≤ $0.02: C1 Sharpe 2.76, C2 2.41.
  - Fills priced > 0.85 only (the "normal" lock trade): C1 +1.3 ¢/share, Sharpe 1.68; C2 +1.15 ¢, Sharpe 1.47.
- **Fragile to cost:** +2¢ slippage turns C1 P&L ex-top-10-games negative (−$120).
- **Decay:** C1 ¢/share by month: Mar +7.1, Apr +6.0, May −0.8, Jun +0.6, Oct +5.7, Nov +0.5, Dec +3.3.
- **Placebo:** beats random side (−0.46¢) and "buy the favourite" (+0.53¢), so the game-state model does add something, but the
  price-matched table shows the gap is small except in the rare cheap-print bucket.

## Conclusion
The NBA state-settled ("lock") edge is real but small: about +1–3 ¢/share, Sharpe ~1.5–3.4 out of sample, ~$10/day at $50 caps,
capacity-capped near $50–60/day. It does not meet Sharpe ≥ 5 or 20 %/day. Not recommended for live capital beyond a micro-probe.
