# HOLD_RESULT (single run of the frozen spec)

World: {'split': 'HOLD', 'n_markets': 36064, 'n_games': 831, 'n_days': 151, 'n_bad_sync_games': 1, 'n_unresolved': 0, 'n_fills': 13113808, 'fill_months': ['2026-03', '2026-04', '2026-05', '2026-06', '2026-09', '2026-10', '2026-11', '2026-12'], 'seasons': (2026, 2027), 'fee': 'market fee_rate (NaN->0)'}

Primary numbers = fills before the game's last ESPN play, base d=15 s, TTL 20 s, $50/signal cap, each market's own fee_rate.

| config | n | trades/day | $/day @ $50 cap | c/share | win | Sharpe x sqrt200 | x sqrt252 | x sqrt365 | game-clustered t | worst game $ | pnl ex top-10 games | pass-bar |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| C1_LOCK_NONML | 3130 | 20.73 | 9.62 | 3.02 | 0.973 | 3.36 | 3.77 | 4.54 | 3.06 | -182.30 | 761.40 | 7/8 |
| C2_LOCK_ALL | 3275 | 21.69 | 10.84 | 2.81 | 0.945 | 2.94 | 3.30 | 3.98 | 2.64 | -272.13 | 790.56 | 6/8 |
| C3_EXACT | 271 | 1.79 | 3.53 | 14.51 | 0.982 | 2.51 | 2.82 | 3.40 | 2.20 | -13.24 | 39.49 | 6/8 |

Pass-bar details, stress, placebos, per-type/month tables, compounding (frozen f), hand-checks: see HOLD_tables.md in this folder; per-config pass-bar flags in hold_headline.json.
