# NBA predictive model vs Polymarket: REPORT

## Plain-language summary

**Nothing passes the pass bar. None of the ideas has a real predictive edge over Polymarket's own prices once costs are included.**

- Public-information team-strength models (Elo-style margin ratings, schedule/rest/travel/altitude adjustments, availability proxy, pace/totals tendencies) forecast NBA games clearly worse than Polymarket at T-30m, T-2h and T-24h. Log-loss gap vs market: about 0.03 nats worse on moneyline and spreads, 0.01-0.02 worse on totals, 0.04-0.08 worse on props.
- The only external source that ties the market is the DraftKings close (from ESPN pickcenter). It is slightly better than Polymarket at T-24h on moneyline in VAL (+0.0138 [0.0059, 0.0224]) but not in TEST (+0.0017). It is also the stored closing line, so it is not a point-in-time input at T-24h and cannot be traded. Polymarket at T-30m is about as accurate as the DK close.
- Only two spread configs were DEV-gated (T-2h S0, T-30m S3). Both lose after costs in VAL and TEST, apart from one TEST maker line (+3.2%, no VAL support).
- Maker (resting) orders lose in almost every configuration, random-side nulls included. That is strong adverse selection: you only get filled when the market trades through you.
- Two apparent signals did not survive out of sample:
  - DEV spread-favourite bias of -5c. It was +1.35c in VAL and +1.06c in TEST, so it was a DEV artefact.
  - In-game momentum: gross edge +4.0c in VAL [1.8, 6.3] but +1.1c in TEST [-1.7, 3.9]. Net ROI +4.8% VAL, -10.4% TEST.

**Closest candidates (all insufficient):**
1. Props taker at T-30m: 29 trades pooled, +$225 on $667, ROI +41% VAL (n=15), +22% TEST (n=14), P(mean <= 0) = 0.096. It does not meet the 5% bar. The props model forecast is worse than the market, props have no DEV period (no markets before 2026-01), and the 29 trades are mostly NO on overpriced "Over" lines. Treat as a hypothesis to test on new data, not an edge.
2. In-game WP rule: +7.3% VAL, -9.4% TEST.
3. DK close information at T-24h. Real but not tradable with this data.

## Setup (details in SPEC.md)

- DEV 2025-10..2025-12, VAL 2026-01..2026-06 (run once), TEST 2026-10-21..2026-12 (run once). Run-once enforced by lock files. SPEC.md with SHA-256 of 23 code files was written before any VAL/TEST number (see SPEC section 9 for a provenance note on a re-run of the hash step, which gave identical hashes).
- Earlier studies used Mar-Dec 2026 for a different (near-settled totals) strategy, never for a pregame/predictive model.
- Decision times T-24h, T-2h, T-30m before game start. Market price is the size-weighted mean of prints before the decision time.
- Fees: a conservative haircut of 0.03 (0.05 from 2026-07-10) applied everywhere, including periods where the real fee was lower. Taker fills need a real taker print within 60s after the decision at cost <= limit, at most 50% of the print, +0.5c slippage. Maker fills need prints trading strictly through the limit, filled at the limit. Sizing is 0.25 Kelly on fresh $10k monthly accounts, at most $50 per market and $100 per game.
- Training of ratings used only games before 2025-10-01. DEV gate: 5-fold CV by game, kept only if mean log-loss gain > 0 and P(gain <= 0) < 0.25.
- Gate result: spreads T-2h (S0, price-only recalibration) and spreads T-30m (S3, with DK). Moneyline and totals failed the gate and are report-only.

## Forecast skill vs Polymarket (gain = LL market - LL source; positive = source better)

| type | time | source | period | n | game-clusters | LL market | LL source | gain (mkt-src) [95% CI] | P(gain<=0) |
|---|---|---|---|---|---|---|---|---|---|
| ingame | run | q_wp_model | TEST | 654 | 295 | 0.6383 | 0.6598 | -0.0214 [-0.0395, -0.0055] | 0.993 |
| ingame | run | q_wp_model | VAL | 1090 | 486 | 0.6301 | 0.6306 | -0.0005 [-0.0158, +0.0149] | 0.514 |
| moneyline | T24h | q_dk | TEST | 338 | 338 | 0.6021 | 0.6004 | +0.0017 [-0.0079, +0.0110] | 0.387 |
| moneyline | T24h | q_dk | VAL | 659 | 659 | 0.5855 | 0.5717 | +0.0138 [+0.0059, +0.0224] | 0.001 |
| moneyline | T24h | q_model | TEST | 338 | 338 | 0.6021 | 0.6369 | -0.0348 [-0.0525, -0.0172] | 1.000 |
| moneyline | T24h | q_model | VAL | 659 | 659 | 0.5855 | 0.5980 | -0.0125 [-0.0273, +0.0023] | 0.947 |
| moneyline | T24h | q_stack | TEST | 338 | 338 | 0.6021 | 0.6093 | -0.0072 [-0.0125, -0.0020] | 0.995 |
| moneyline | T24h | q_stack | VAL | 659 | 659 | 0.5855 | 0.5865 | -0.0010 [-0.0067, +0.0049] | 0.626 |
| moneyline | T30m | q_dk | TEST | 352 | 352 | 0.5977 | 0.5990 | -0.0013 [-0.0044, +0.0018] | 0.788 |
| moneyline | T30m | q_dk | VAL | 656 | 656 | 0.5746 | 0.5748 | -0.0002 [-0.0035, +0.0030] | 0.510 |
| moneyline | T30m | q_model | TEST | 352 | 352 | 0.5977 | 0.6351 | -0.0374 [-0.0544, -0.0200] | 1.000 |
| moneyline | T30m | q_model | VAL | 656 | 656 | 0.5746 | 0.6014 | -0.0268 [-0.0429, -0.0108] | 0.999 |
| moneyline | T30m | q_stack | TEST | 352 | 352 | 0.5977 | 0.5988 | -0.0011 [-0.0026, +0.0005] | 0.928 |
| moneyline | T30m | q_stack | VAL | 656 | 656 | 0.5746 | 0.5778 | -0.0032 [-0.0074, +0.0011] | 0.932 |
| props | T30m | q_model | TEST | 1582 | 332 | 0.6411 | 0.7235 | -0.0824 [-0.1092, -0.0552] | 1.000 |
| props | T30m | q_model | VAL | 3380 | 483 | 0.6644 | 0.7080 | -0.0436 [-0.0590, -0.0287] | 1.000 |
| props | T30m | q_prior | TEST | 1582 | 332 | 0.6411 | 0.6620 | -0.0209 [-0.0315, -0.0099] | 1.000 |
| props | T30m | q_prior | VAL | 3380 | 483 | 0.6644 | 0.6683 | -0.0039 [-0.0109, +0.0028] | 0.876 |
| spreads | T24h | q_dk | TEST | 200 | 98 | 0.6634 | 0.6611 | +0.0023 [-0.0302, +0.0355] | 0.449 |
| spreads | T24h | q_dk | VAL | 329 | 192 | 0.6468 | 0.6440 | +0.0029 [-0.0128, +0.0184] | 0.369 |
| spreads | T24h | q_model | TEST | 200 | 98 | 0.6634 | 0.6920 | -0.0286 [-0.0693, +0.0134] | 0.915 |
| spreads | T24h | q_model | VAL | 329 | 192 | 0.6468 | 0.6572 | -0.0103 [-0.0498, +0.0259] | 0.733 |
| spreads | T24h | q_stack | TEST | 200 | 98 | 0.6634 | 0.6730 | -0.0095 [-0.0398, +0.0182] | 0.745 |
| spreads | T24h | q_stack | VAL | 329 | 192 | 0.6468 | 0.6461 | +0.0007 [-0.0288, +0.0249] | 0.508 |
| spreads | T30m | q_dk | TEST | 3012 | 352 | 0.6868 | 0.6852 | +0.0015 [-0.0034, +0.0061] | 0.269 |
| spreads | T30m | q_dk | VAL | 1943 | 626 | 0.6673 | 0.6686 | -0.0014 [-0.0048, +0.0020] | 0.794 |
| spreads | T30m | q_model | TEST | 3012 | 352 | 0.6868 | 0.7114 | -0.0247 [-0.0431, -0.0061] | 0.996 |
| spreads | T30m | q_model | VAL | 1943 | 626 | 0.6673 | 0.7021 | -0.0348 [-0.0576, -0.0131] | 0.999 |
| spreads | T30m | q_stack | TEST | 3012 | 352 | 0.6868 | 0.6964 | -0.0096 [-0.0137, -0.0054] | 1.000 |
| spreads | T30m | q_stack | VAL | 1943 | 626 | 0.6673 | 0.6951 | -0.0278 [-0.0443, -0.0105] | 1.000 |
| total | T24h | q_dk | TEST | 214 | 100 | 0.6707 | 0.6650 | +0.0057 [-0.0140, +0.0263] | 0.291 |
| total | T24h | q_dk | VAL | 357 | 195 | 0.6935 | 0.6918 | +0.0017 [-0.0164, +0.0200] | 0.435 |
| total | T24h | q_model | TEST | 214 | 100 | 0.6707 | 0.6764 | -0.0057 [-0.0498, +0.0364] | 0.597 |
| total | T24h | q_model | VAL | 357 | 195 | 0.6935 | 0.6844 | +0.0091 [-0.0234, +0.0420] | 0.285 |
| total | T24h | q_stack | TEST | 214 | 100 | 0.6707 | 0.6788 | -0.0081 [-0.0324, +0.0162] | 0.755 |
| total | T24h | q_stack | VAL | 357 | 195 | 0.6935 | 0.6805 | +0.0130 [-0.0045, +0.0304] | 0.065 |
| total | T30m | q_dk | TEST | 5240 | 352 | 0.6005 | 0.5976 | +0.0029 [-0.0008, +0.0067] | 0.077 |
| total | T30m | q_dk | VAL | 3135 | 660 | 0.6845 | 0.6855 | -0.0009 [-0.0042, +0.0026] | 0.707 |
| total | T30m | q_model | TEST | 5240 | 352 | 0.6005 | 0.6240 | -0.0235 [-0.0384, -0.0087] | 1.000 |
| total | T30m | q_model | VAL | 3135 | 660 | 0.6845 | 0.6939 | -0.0093 [-0.0281, +0.0081] | 0.849 |
| total | T30m | q_stack | TEST | 5240 | 352 | 0.6005 | 0.6030 | -0.0025 [-0.0070, +0.0017] | 0.866 |
| total | T30m | q_stack | VAL | 3135 | 660 | 0.6845 | 0.6857 | -0.0011 [-0.0034, +0.0010] | 0.844 |
Moneyline baselines at T-30m (gain vs market): constant -0.115 / -0.098, simple Elo -0.029 / -0.037, full model -0.027 / -0.037, DK -0.0002 / -0.0013 (VAL / TEST). Schedule and availability extras add only about 0.002 over plain Elo. Full file: `forecast_skill_moneyline_baselines.csv`.

Injury timing (idea 2): no timestamped historical injury source exists, so a proxy of rotation players who missed the previous game was used. The market residual slope on this proxy is 0.109 (se 0.107) DEV, 0.024 (se 0.084) VAL, 0.095 (se 0.131) TEST, against the model's 0.156. The market shows no significant under-reaction to publicly knowable absences. A real test needs news timestamps.

## Trading results

### DEV-gated strategies (spreads)

**DEV-gated strategies (spreads: T-2h stack S0, T-30m stack S3)**

| strategy (type / time / mode) | period | trades | win % | ROI per $ staked | c/share | Sharpe | return on $10k | max DD | worst fresh month | trades/day |
|---|---|---|---|---|---|---|---|---|---|---|
| spreads / T2h / taker | VAL | 117 | 46.2 | -0.9% | -0.4 | -0.11 | -0.2% | -4.6% | -3.2% | 1.7 |
| spreads / T2h / maker | VAL | 1217 | 44.0 | -15.4% | -8.0 | -5.39 | -88.3% | -58.6% | -31.6% | 10.1 |
| spreads / T2h / maker | TEST | 469 | 53.7 | +3.2% | +1.6 | +1.02 | +5.8% | -8.6% | -1.3% | 10.2 |
| spreads / T30m / taker | VAL | 288 | 46.2 | -8.9% | -4.7 | -1.65 | -5.9% | -7.3% | -2.7% | 2.8 |
| spreads / T30m / taker | TEST | 18 | 38.9 | -30.8% | -18.5 | -4.42 | -2.2% | -2.5% | -1.4% | 1.6 |
| spreads / T30m / maker | VAL | 1279 | 47.8 | -20.5% | -12.0 | -7.82 | -117.3% | -70.2% | -35.1% | 10.7 |
| spreads / T30m / maker | TEST | 451 | 58.3 | -5.0% | -2.9 | -1.79 | -8.0% | -13.9% | -11.8% | 9.4 |
### Other pre-specified ideas (in-game, props)

**Other pre-specified ideas (not DEV-gateable: in-game rules, props)**

| strategy (type / time / mode) | period | trades | win % | ROI per $ staked | c/share | Sharpe | return on $10k | max DD | worst fresh month | trades/day |
|---|---|---|---|---|---|---|---|---|---|---|
| ingame_wp / run / taker | VAL | 525 | 50.9 | +7.3% | +3.5 | +1.30 | +8.6% | -9.5% | -2.5% | 4.6 |
| ingame_wp / run / taker | TEST | 349 | 44.1 | -9.4% | -4.5 | -2.08 | -7.5% | -8.1% | -4.6% | 7.4 |
| ingame_momentum / run / taker | VAL | 450 | 53.1 | +4.8% | +2.4 | +1.06 | +4.8% | -5.3% | -1.4% | 3.9 |
| ingame_momentum / run / taker | TEST | 255 | 51.8 | -10.4% | -5.4 | -2.50 | -6.3% | -9.8% | -7.4% | 5.4 |
| props / T2h / taker | VAL | 19 | 31.6 | -58.4% | -23.8 | -7.64 | -2.2% | -2.1% | -1.1% | 1.1 |
| props / T2h / taker | TEST | 7 | 42.9 | +39.5% | +17.6 | +4.41 | +0.5% | -0.3% | +0.1% | 1.2 |
| props / T2h / maker | VAL | 911 | 45.4 | -16.8% | -8.3 | -5.43 | -46.2% | -39.5% | -19.6% | 8.8 |
| props / T2h / maker | TEST | 430 | 45.8 | -12.5% | -6.5 | -5.29 | -16.0% | -16.9% | -11.2% | 9.0 |
| props / T30m / taker | VAL | 15 | 66.7 | +41.3% | +19.8 | +4.50 | +1.7% | -0.9% | -0.2% | 1.2 |
| props / T30m / taker | TEST | 14 | 64.3 | +21.9% | +10.6 | +2.16 | +0.6% | -0.4% | -0.8% | 1.1 |
| props / T30m / maker | VAL | 706 | 51.8 | -6.7% | -3.4 | -2.19 | -12.0% | -11.8% | -5.3% | 6.8 |
| props / T30m / maker | TEST | 310 | 50.6 | -9.3% | -4.9 | -3.08 | -8.7% | -9.3% | -6.9% | 6.6 |
### Report-only (failed DEV forecast gate; ratings stack S1)

Taker samples are tiny and noisy (for example moneyline T-24h taker: +55% VAL on 39 trades, -100% TEST on 2). No weight should be put on them.

**Report-only (failed the DEV forecast gate; ratings stack S1 shown for information)**

| strategy (type / time / mode) | period | trades | win % | ROI per $ staked | c/share | Sharpe | return on $10k | max DD | worst fresh month | trades/day |
|---|---|---|---|---|---|---|---|---|---|---|
| moneyline / T24h / maker | VAL | 575 | 37.9 | -6.2% | -1.9 | -1.17 | -16.8% | -33.3% | -16.4% | 4.8 |
| moneyline / T24h / maker | TEST | 250 | 35.6 | -23.8% | -8.8 | -6.15 | -27.5% | -23.8% | -15.8% | 5.2 |
| moneyline / T24h / taker | VAL | 39 | 46.2 | +55.2% | +19.2 | +4.14 | +3.0% | -0.5% | +0.0% | 1.2 |
| moneyline / T24h / taker | TEST | 2 | 0.0 | -100.0% | -16.0 | +nan | -0.3% | -0.0% | -0.2% | 1.0 |
| moneyline / T2h / maker | VAL | 497 | 29.2 | -16.4% | -4.1 | -3.04 | -37.2% | -40.7% | -15.9% | 4.5 |
| moneyline / T2h / maker | TEST | 134 | 31.3 | -16.6% | -5.3 | -3.25 | -9.5% | -7.6% | -4.7% | 2.9 |
| moneyline / T2h / taker | VAL | 98 | 21.4 | +11.6% | +3.1 | +0.74 | +1.8% | -5.4% | -2.9% | 1.6 |
| moneyline / T2h / taker | TEST | 2 | 50.0 | -6.1% | -3.3 | +nan | -0.1% | -0.5% | -0.5% | 1.0 |
| moneyline / T30m / maker | VAL | 418 | 25.6 | -22.8% | -5.5 | -4.16 | -42.9% | -41.0% | -13.7% | 4.1 |
| moneyline / T30m / maker | TEST | 54 | 33.3 | -27.0% | -10.0 | -3.83 | -6.1% | -7.1% | -4.2% | 1.6 |
| moneyline / T30m / taker | VAL | 127 | 22.0 | +8.7% | +2.3 | +0.63 | +1.7% | -6.2% | -3.7% | 1.8 |
| moneyline / T30m / taker | TEST | 3 | 66.7 | +53.6% | +27.9 | +nan | +0.3% | 0.0% | -0.1% | 1.5 |
| total / T24h / maker | VAL | 252 | 58.3 | +11.6% | +6.0 | +2.12 | +14.0% | -7.5% | -2.8% | 3.0 |
| total / T24h / maker | TEST | 129 | 48.8 | -5.6% | -2.9 | -1.59 | -3.3% | -5.6% | -3.7% | 3.7 |
| total / T2h / maker | VAL | 1017 | 44.3 | -8.3% | -4.1 | -2.09 | -32.8% | -36.3% | -17.5% | 8.1 |
| total / T2h / maker | TEST | 613 | 49.8 | -6.9% | -3.5 | -2.35 | -14.3% | -18.9% | -17.5% | 13.0 |
| total / T30m / maker | VAL | 698 | 52.0 | -4.7% | -2.5 | -1.21 | -12.3% | -27.6% | -20.6% | 5.9 |
| total / T30m / maker | TEST | 543 | 49.7 | -8.8% | -4.6 | -2.80 | -16.7% | -21.3% | -16.6% | 11.3 |
| total / T30m / taker | VAL | 17 | 52.9 | -2.0% | -1.2 | -0.23 | -0.1% | -0.8% | -0.7% | 1.0 |
| total / T30m / taker | TEST | 16 | 50.0 | -10.7% | -5.7 | -1.15 | -0.3% | -1.2% | -0.7% | 1.3 |
### Pooled VAL+TEST bootstrap, deflated Sharpe, and nulls

Game-cluster bootstrap. Deflated Sharpe uses N_trials = 60. Most maker strategies have P(mean <= 0) near 1, and deflated Sharpe is about 0 for all strategies.

| strategy | gated | VAL+TEST trades | mean P&L/trade | 95% CI | P(mean<=0) | ROI VAL | ROI TEST | deflated Sharpe prob | null ROI: random side | favourite | market price | shuffled |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ingame_momentum / run / taker | yes | 705 | $-0.21 | [$-2.33, $+2.00] | 0.586 | +4.8% | -10.4% | 0.006 |  |  |  |  |
| ingame_wp / run / taker | yes | 874 | $+0.13 | [$-2.40, $+2.62] | 0.444 | +7.3% | -9.4% | 0.012 |  |  |  |  |
| moneyline / T24h / maker | no | 825 | $-5.36 | [$-9.55, $-1.06] | 0.991 | -6.2% | -23.8% | 0.000 | -10.3% | -4.3% | +0.3% | -18.3% |
| moneyline / T24h / taker | no | 41 | $+6.63 | [$-1.19, $+15.75] | 0.054 | +55.2% | -100.0% | 0.327 | +22.1% | -8.3% |  | +11.6% |
| moneyline / T2h / maker | no | 631 | $-7.40 | [$-12.37, $-2.16] | 0.997 | -16.4% | -16.6% | 0.000 | -14.3% | -6.2% | -13.4% | -16.4% |
| moneyline / T2h / taker | no | 100 | $+1.79 | [$-5.83, $+11.04] | 0.343 | +11.6% | -6.1% | 0.027 | -26.7% | -6.9% | -77.7% | +7.3% |
| moneyline / T30m / maker | no | 472 | $-10.39 | [$-15.77, $-4.29] | 0.999 | -22.8% | -27.0% | 0.000 | -6.8% | -5.5% | -14.6% | -20.9% |
| moneyline / T30m / taker | no | 130 | $+1.58 | [$-5.40, $+9.45] | 0.362 | +8.7% | +53.6% | 0.031 | +20.0% | -3.5% | -17.2% | +2.8% |
| props / T2h / maker | yes | 1341 | $-4.64 | [$-6.41, $-2.78] | 1.000 | -16.8% | -12.5% | 0.000 | -18.2% | -5.6% |  |  |
| props / T30m / maker | yes | 1016 | $-2.04 | [$-3.84, $-0.22] | 0.988 | -6.7% | -9.3% | 0.000 | -14.2% | -6.4% |  |  |
| spreads / T24h / maker | no | 391 | $-7.28 | [$-12.59, $-2.15] | 0.997 | -17.8% | -10.4% | 0.000 | -19.5% | +3.6% | -2.3% | -17.3% |
| spreads / T2h / maker | yes | 1686 | $-4.90 | [$-7.70, $-2.20] | 1.000 | -15.4% | +3.2% | 0.000 | -8.0% | -6.7% | -10.7% | -10.9% |
| spreads / T2h / taker | yes | 117 | $-0.20 | [$-5.83, $+5.22] | 0.535 | -0.9% |  | 0.008 | +0.2% | +10.7% | -100.0% | -0.9% |
| spreads / T30m / maker | yes | 1730 | $-7.24 | [$-9.70, $-4.94] | 1.000 | -20.5% | -5.0% | 0.000 | -12.7% | -6.2% | -16.7% | -16.5% |
| spreads / T30m / taker | yes | 306 | $-2.65 | [$-6.27, $+1.13] | 0.912 | -8.9% | -30.8% | 0.000 | -0.5% | -11.7% | -28.3% | -8.8% |
| total / T24h / maker | no | 381 | $+2.81 | [$-3.05, $+8.30] | 0.173 | +11.6% | -5.6% | 0.085 | -4.1% | -4.4% | +0.1% | +4.6% |
| total / T2h / maker | no | 1630 | $-2.89 | [$-5.65, $-0.23] | 0.985 | -8.3% | -6.9% | 0.000 | -3.9% | -4.5% | -4.6% | -3.6% |
| total / T30m / maker | no | 1241 | $-2.33 | [$-5.01, $+0.37] | 0.952 | -4.7% | -8.8% | 0.000 | -2.6% | -4.2% | -1.9% | -3.9% |
| total / T30m / taker | no | 33 | $-1.05 | [$-9.48, $+6.60] | 0.615 | -2.0% | -10.7% | 0.005 | -13.4% | -2.4% | +87.1% | -0.9% |
Null columns (random side, favourite, market price, shuffled features) are filled only for the strategies where they were run. Maker random-side nulls lose about 8-20%, similar to the model, which shows the loss comes from the fill mechanism and not from the model.

## Pass bar scorecard

| criterion | result |
|---|---|
| Model beats market log loss on VAL and TEST for traded types | FAIL (stack and model worse in every traded type) |
| Profitable after costs in VAL and TEST | FAIL (only isolated pockets, never both periods on a sizeable sample) |
| Bootstrap P(mean <= 0) < 5% on VAL+TEST | FAIL (closest: props taker T-30m at 0.096) |
| Beats all nulls | FAIL |
| Worst fresh $10k month >= -20% | FAIL for several maker strategies (down to -35%); OK for takers, whose samples are tiny |

## Capacity

`capacity.csv` sweeps per-market caps of $10 to $250. ROI is negative at every cap for gated spreads. Taker fills are sparse (0 to 3 per day), so capacity is bounded by liquidity rather than by edge decay. There is no edge to scale.

## Where an edge could come from, and what we found

- Pregame prices at T-30m already match the DK close and beat public-information ratings by about 0.03 nats. Closing that gap would take information the market lacks (timestamped lineup or injury news, tracking data), which was not available here.
- Maker orders suffer adverse selection of roughly 8-20% ROI, enough to erase any modest forecast edge.
- In-game scoring-run overreaction exists in VAL gross terms but did not replicate in TEST.

## Limitations

- No historical injury-report timestamps. Idea 2 used a conservative proxy and could not test news speed.
- DK close timing: stored closing line, so allowed only at T-30m for tradable variants.
- Props have no DEV period; the props model was run once on VAL and TEST with a pre-registered 0.5 shrink and a hard-coded rebounds scale.
- Referee crew data was not available point-in-time, so idea 4 is totals with pace/rest/shooting regression only. First-half markets were enumerated but not traded. Behavioural biases (idea 5) were tested only as the DEV favourite bias, which did not replicate.
- ESPN play-by-play states for the in-game test run only through 2026-12-11. The slice after 2026-12-12 has no trade rows for any strategy.
- The fee haircut is conservative before 2026-02-18, which understates earlier profitability somewhat. It does not change any conclusion, since the model loses on log loss before trading costs.

## Files

- `SPEC.md`: models, configs, pass bar, code SHA-256.
- `HAND_CHECK.txt`: 3 trades traced to raw Polymarket prints and ESPN finals (all consistent).
- `LEAKAGE_AUDIT.txt`: automated point-in-time checks (all PASS, with structural notes).
- `equity_per_dollar.png`, `calibration.png`.
- CSVs: `forecast_skill*.csv`, `trading_summary_core.csv`, `trading_summary_ideas.csv`, `per_period_table.csv`, `pooled_bootstrap.csv`, `monthly_accounts.csv`, `capacity.csv`, `dev_gate_log.csv`, `diag_injury_absences.csv`, `trades_core.csv.gz`, `trades_ideas.csv.gz`.
- Code: `/home/user/nba/src/predict/`. Intermediates: `/home/user/nbadata/predict/` (about 200 MB).
