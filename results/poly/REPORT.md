# Polymarket NBA market + trade dataset

Data: `/home/user/nbadata/poly/` (markets.parquet, fills/ym=YYYY-MM/, game_map.parquet, new_wallet_map.parquet). Code: `/home/user/nba/src/poly/`
(enum_events.py -> build_markets.py -> fetch_fills.py -> finalize.py -> game_map.py -> finish.py). ~300 MB on disk, no raw JSON kept.

## HOLD RULE (hard)
Markets with `split == 'HOLD'` (game_date 2026-03-01..2026-12-08) must NOT be used to compute any price-vs-outcome statistic, strategy P&L,
calibration or win-rate. Only completeness / count / schema checks are allowed on HOLD. (The ESPN-winner check below was run on HOLD as a data
check and reports match counts only.) DEV = 2025-10-21..2025-12-31, VAL = 2026-01-01..2026-02-28. Split is by slug game_date (US local).

## Sources
* Tape: `/home/user/v4data_thick` (on-chain OrderFilled, clean fills, through 2026-01-25). 5.59M NBA rows kept (`source='tape'`).
* Gamma API (`events/keyset?tag_id=745`, closed=true and closed=false; 4,340+166 events) -> all NBA single-game events with slug
  `nba-<away>-<home>-YYYY-MM-DD[-suffix]` dated 2025-10-21..2026-12-08: 220k markets, 2,095 events, 1,760 games. Futures excluded.
* Data API v2 `https://data-api.polymarket.com/v2/trades` (`event_id=` or `condition=`, keyset cursor, limit 1000), User-Agent `research-client/1.0`,
  <=4 concurrent, backoff, resumable. 14.0M maker rows (`source='api'`) for markets not fully covered by the tape, plus 8.3k markets in a Gamma volume hole (see issues).
* ESPN scoreboard `site.api.espn.com/apis/site/v2/sports/basketball/nba/scoreboard?dates=YYYYMMDD` for game_map.

## Schema semantics (identical to the tape `fills`)
`fills`: ts (int32, unix seconds = on-chain block time), market_id (Gamma market id), condition_id, yes_price (price of the YES token; 1-p if the NO token traded),
size (shares), tby (taker bought YES-equivalent: taker BUY of YES token or SELL of NO token), maker_id / taker_id (dense wallet ids, tape id space = `wallets.parquet`;
wallets unseen by the tape get ids >= 2,000,000, map in `new_wallet_map.parquet` keyed by first 8 address bytes hex), mtok (token the MAKER traded: 0=YES, 1=NO),
fk, rn (tape source keys; NULL for api), txh (8-byte tx-hash key; NULL for tape), source ('tape'|'api').
* One row per resting (maker) order hit - a taker order sweeping k makers gives k rows. Taker-only (aggressor-order) rows are NOT stored; they equal
  fills grouped by (txh, taker_id). API construction: pull `taker_only=true` (taker rows) and `false` (taker+maker rows); maker rows = false minus true (multiset),
  each tagged with the taker wallet/direction of its (tx, condition). Verified on market 1003874: 6,192 maker rows, identical share total/USD/tby/mtok mix to the tape,
  ~98% row-level matches by (ts, price, size), maker/taker wallet-id agreement 95%/99% on matched rows (residual = ambiguity among identical keys).
* Exchange-summary rows (taker_id in the two exchange contracts) are not present in the API and excluded from the tape fills.
* `usd` in this report = sum(size*yes_price) (YES-equivalent notional, same as tape `usd`). Gamma `volume` is in SHARES (equals sum of size).
* Dedupe: key (market_id, ts, round(yes_price,4), round(size,2), tby, occurrence#); tape preferred. 37k API rows duplicated tape rows and were dropped.

## markets.parquet
One row per Gamma market: market_id, condition_id, yes_token/no_token (clobTokenIds[0]/[1]), yes_outcome/no_outcome (outcome names; first outcome = YES token),
slug, question, event_id, event_slug, game_date, away, home (abbrevs from event teams, = slug order away-home), market_type (moneyline, spread, total, 1h_*, q1..q4_*,
team_total, 1h_team_total, 2h_team_total, player_points/rebounds/assists/threes/steals/blocks, other), sports_market_type (raw Gamma), line (spreads: handicap of the YES team parsed from
question e.g. -6.5; totals/props: O/U line; Gamma's own `line` kept as line_gamma - its sign is unreliable for 1h spreads), yes_team (moneyline/spread/team_total), player,
yes_final (1/0/0.5 from outcomePrices; null if unresolved: DEV 74 / VAL 21 / HOLD 28 markets), created/start/end/closed/game_start/accepting_orders ts, fee fields
(fees_enabled, fee_type, fee_rate, fee_exponent, fee_taker_only, fee_rebate_rate, maker/taker_base_fee), neg_risk, gamma_volume (shares), tick_size, poly_game_id, final_score,
split, n_fills/n_tape/n_api/shares/usd/first_ts/last_ts (from fills), espn_event_id.

## Counts by split x market_type (markets / fills / USD volume in $M)
| market_type | markets DEV | markets VAL | markets HOLD | fills DEV | fills VAL | fills HOLD | usd_M DEV | usd_M VAL | usd_M HOLD |
|---|---|---|---|---|---|---|---|---|---|
| 1h_moneyline | 476 | 403 | 831 | 10,878 | 27,306 | 51,364 | 0.84 | 0.87 | 1.88 |
| 1h_spread | 858 | 773 | 7,499 | 6,775 | 24,804 | 49,487 | 0.49 | 0.42 | 2.32 |
| 1h_team_total | 0 | 0 | 3,941 | 0 | 0 | 894 | 0.00 | 0.00 | 0.03 |
| 1h_total | 1,127 | 983 | 7,107 | 12,332 | 22,604 | 91,816 | 0.77 | 0.59 | 3.41 |
| 2h_team_total | 0 | 0 | 3,443 | 0 | 0 | 13 | 0.00 | 0.00 | 0.00 |
| moneyline | 504 | 404 | 852 | 2,926,326 | 3,774,090 | 7,975,022 | 439.93 | 495.60 | 1,000.25 |
| other | 0 | 0 | 5,986 | 0 | 0 | 3,417 | 0.00 | 0.00 | 0.06 |
| player_assists | 1,371 | 3,857 | 19,757 | 2,627 | 52,878 | 110,748 | 0.13 | 1.03 | 1.94 |
| player_blocks | 0 | 0 | 2,840 | 0 | 0 | 450 | 0.00 | 0.00 | 0.01 |
| player_points | 1,453 | 4,030 | 28,424 | 2,878 | 63,458 | 183,729 | 0.15 | 1.45 | 4.07 |
| player_rebounds | 1,450 | 4,030 | 27,647 | 2,342 | 55,102 | 123,941 | 0.14 | 1.01 | 3.16 |
| player_steals | 0 | 0 | 7,122 | 0 | 0 | 878 | 0.00 | 0.00 | 0.05 |
| player_threes | 0 | 0 | 18,338 | 0 | 0 | 8,148 | 0.00 | 0.00 | 0.20 |
| q1_moneyline | 0 | 0 | 1 | 0 | 0 | 99 | 0.00 | 0.00 | 0.00 |
| q1_spread | 0 | 0 | 2,420 | 0 | 0 | 2,684 | 0.00 | 0.00 | 0.16 |
| q1_team_total | 0 | 0 | 1 | 0 | 0 | 5 | 0.00 | 0.00 | 0.00 |
| q1_total | 0 | 0 | 4,167 | 0 | 0 | 5,101 | 0.00 | 0.00 | 0.19 |
| q2_spread | 0 | 0 | 1,745 | 0 | 0 | 653 | 0.00 | 0.00 | 0.02 |
| q2_total | 0 | 0 | 1,864 | 0 | 0 | 1,597 | 0.00 | 0.00 | 0.05 |
| q3_spread | 0 | 0 | 2,399 | 0 | 0 | 1,191 | 0.00 | 0.00 | 0.04 |
| q3_total | 0 | 0 | 2,545 | 0 | 0 | 2,426 | 0.00 | 0.00 | 0.10 |
| q4_spread | 0 | 0 | 1,765 | 0 | 0 | 473 | 0.00 | 0.00 | 0.02 |
| q4_total | 0 | 0 | 1,318 | 0 | 0 | 719 | 0.00 | 0.00 | 0.02 |
| spread | 1,439 | 1,651 | 14,743 | 240,388 | 736,595 | 2,629,272 | 74.46 | 134.29 | 379.11 |
| team_total | 0 | 0 | 8,976 | 0 | 0 | 5,473 | 0.00 | 0.00 | 0.22 |
| total | 2,441 | 2,485 | 14,385 | 236,152 | 728,739 | 2,334,002 | 41.87 | 94.62 | 239.60 |

Totals: DEV 11,119 markets / 3.44M fills / $559M; VAL 18,616 / 5.49M / $730M; HOLD 190,116 / 13.58M / $1,637M (22.5M fills overall, $2.93B). Most prop/quarter markets
have zero trades (markets with fills are a minority; see with_fills in the build).

## Completeness checks
* Of 91,401 markets with Gamma volume>0: 90,913 (99.5%) have fill share-sum within 1% of Gamma volume, 90,992 within 5%, 11 have zero fills.
* 10 random markets with Gamma volume>1000 (seed 7): fill share-sum equals Gamma volume to <1e-6 relative in all 10 (e.g. nba-okc-lal-2026-05-09: 12,627 fills, 4,446,541.28 shares vs 4,446,541.28; nba-den-det-2026-11-30-total-219pt5: 891 fills, 268,912.20 vs 268,912.20; VAL player prop 69 fills 8,059.3 vs 8,059.3).
* Tape-covered markets: 15,764 of 16,082 tape-period volume markets matched Gamma within 1% and were not refetched; the rest were refetched and merged.
* Moneylines: every one of 1,760 games has exactly one moneyline market; first fill precedes game start in 99.9%, last fill is 0-6h after start (typical game length) in 94.8% (median +4.6h).

## Verification (5 random moneylines, seed 3)
YES token = first outcome (team name) in all 5; Polymarket resolution matched ESPN winner in 5/5 (2 DEV, 1 VAL, 2 HOLD). Fill timestamps run from ~87-152h before start to ~3-5h after.
Whole-population check (ESPN-matched moneylines): DEV 504/504 match, VAL 402/404, HOLD 833/833 (counts only). The 2 VAL misses (2026-01-25 dal@mil, den@mem) are
postponed games (game_start_ts in March/April) matched to the originally scheduled ESPN event.

## game_map.parquet
1,760 games; 1,741 matched to an ESPN event id (98.9%). Team map poly->ESPN: gsw->GS, nop->NO, sas->SA, nyk->NY, uta->UTAH, was->WSH, others uppercase; verified by the match rate (a reversed
home/away fallback matched 0 extra). Unmatched 19, all 2026-04-29..2026-06-19 playoff games (ESPN scoreboard lists different matchups for those dates, e.g. phx-okc, sas-por, atl-nyk, min-den,
hou-lal, phi-nyk, lal-okc, cle-nyk, sas-nyk; possibly Gamma games on dates with series scheduling differences) - list in the table `matched=False`. Note game_date is Polymarket slug local date; ESPN
match allows +-1 day.

## Fees
Gamma per-market fee fields (counts by game month): through 2026-02 no fee fields (feesEnabled false/null). 2026-03: 664 markets `sports_fees_v2` (rate 0.03, exponent 1, takerOnly, rebateRate 0.25) -
the first ones appear for games from ~2026-03-30, consistent with the 2026-03-30 change; the rest of March has none. 2026-04..06: `sports_fees_v2` rate 0.03 (11k markets) with a few `sports_fees_v3` (rate 0.05, rebate 0.15).
2026-10..12 (2026-27 season): `sports_fees_v3` rate 0.05 on ~130k markets, and `zero_fees` (rate 0) on 37.5k mostly-October markets. Polymarket docs (docs.polymarket.com/trading/fees, fetched 2026-12): taker fee =
C x feeRate x p x (1-p), sports taker rate 0.05, makers never charged, fees fund maker rebates; the page gives no effective dates. So the project default of rate 0.03 matches the 2026-03-30..~2026 season-end
`sports_fees_v2` schedule; from the 2026-27 season the Gamma schedule is 0.05 (v3). Pre-2026-03-30 NBA trades paid no fee. Use per-market `fee_rate` rather than a global constant.

## Known issues
1. Gamma `volume` is 0 for ~68% of markets with game dates 2026-03-04..2026-03-25 although trades exist (161 moneylines). These were fetched anyway (zero-volume sweep for March 2026); their `gamma_volume` stays 0, use `shares`.
   Markets with Gamma volume 0 outside March 2026 were not fetched (all other months have 0 zero-volume moneylines, so risk is limited to thin props).
2. Container restart mid-fetch; resumed from the manifest (no data lost).
3. `fk`/`rn` NULL for api rows, `txh` NULL for tape rows; wallet ids for api rows are via full address -> tape id map (~95-99% id agreement on overlap tests).
4. 128k markets have no Gamma volume and no fills (mostly props/quarters, as expected). 11 volume>0 markets have zero fills (API empty).
5. ESPN: 19 unmatched games; 2 postponed games mis-matched. 2026-09 fills partition = pre-game trading on early 2026-27 markets.
6. Price->outcome checks beyond the ESPN count check were deliberately NOT run on HOLD.
