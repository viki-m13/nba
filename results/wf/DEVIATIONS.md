# Walk-forward deviations / clarifications (dated 2026-12-10; all written without changing the pre-declared selection rule or grid)

1. **Grid size / EXACT duplicates.** Grid is the 16 configs of WF_SPEC.md. For exact_only configs p_side = 1 always, so p_min 0.98 and 0.99 produce identical trades
   (X_p0.98_e0.005 == X_p0.99_e0.005, X_p0.98_e0.01 == X_p0.99_e0.01). Only 14 distinct trade sets exist; ties are broken by the pre-declared rule (higher c/share, then grid order -> X_p0.98_*).
2. **Game-day definition.** Days = `World.days` of the frozen code (game_date of the first market of each ESPN event, bad-sync games and unresolved markets removed): 274 days in total
   (DEV 70 + VAL 53 + HOLD 151), 263 test days from 2025-11-01. Months of test folds are by that same day. (Per-market game_date has 158 HOLD days; not used.)
3. **HOLD world rebuilt, not re-run.** `run_hold.py` is one-shot and guarded, so `src/wf/wfworld.py` rebuilds the HOLD World with the identical loader calls (markets filtered to the six
   types and n_fills>0, load_fills, build_states, bad_sync_games, build_panel) and caches it in /home/user/nbadata/wf_cache. Reproduces HOLD_RESULT.md exactly (3130/3275/271 fills, same c/share).
4. **Fee versions.** Simulations use the frozen engine with `market_fee=True` (NaN -> 0). The conservative P&L is recomputed from the stored fill (outcome, px, shares) with fee_rate = max(fee_rate_used, 0.03).
   Selection is done separately per fee version using that version's own training P&L. The conservative fee also overrides `fee_rate_used` in the compounding sim.
5. **Stress variants.** +1c/+2c slippage and d=30 s re-simulate every grid config; the *chosen config per month is kept from the baseline selection* (selection is not redone under stress).
   'ex price<=0.02' main row = post-filter of the baseline-selected trades (printed price <= 0.02). An additional row re-does the selection after removing those fills from the training data - reported as a separate path, not the headline.
6. **Comparison window.** Fixed C1/C2/C3 and all walk-forward variants are evaluated over the same 263 days (2025-11-01..2026-12-08). 2025-10 (8 game days) is training only; the DEV/VAL/HOLD sums of fixed configs therefore
   differ slightly from earlier reports that include October.
7. **First fold weak.** 2025-11 has exactly one config with >= 50 training trades (L_ALL6_p0.95_e0.01, 61 trades). Rule was applied as written; flagged in the report. The 'start 2025-12' variant is the main run minus Nov
   (expanding window makes them identical afterwards).
8. **Compounding.** src/strat/compound.py used unchanged (capacity sweep via the per-world tape, then simulate_bankroll with f=0.25). The daily growth is evaluated over all 263 days (no-trade days = x1.0).
9. **Hand-check selection.** 3 trades drawn at random (seeded) from walk-forward fills priced > $0.50 across types total / 1h_spread / spread, to check the normal lock trade (cheap-print trades are analysed separately via the ex<=0.02 rows).
10. Dec 2026 is partial (to 12-08, 8 game days); 2026-06 has only 5 game days. Sharpe-within-month for those months is nearly meaningless.
