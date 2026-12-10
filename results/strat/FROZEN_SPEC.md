# FROZEN SPEC (frozen 2026-12-10; HOLD NOT RUN)

Strategy family: **lock harvest** - buy outcomes that the running ESPN game state makes (near-)certain, in thin Polymarket ladder markets where
sellers are slow/stale, at a printed price below model probability minus an edge, and hold to resolution.  Three configs (from `src/strat/frozen.py`),
each passed the PREREG bar on VAL (run once; rerun byte-identical, see DEVIATIONS.md).  They are one family with different filters; HOLD result is
reported for all three, none selected after the fact.

## Rules (common)
- Universe: markets with split == 'HOLD' of types in the config; unresolved (null yes_final) excluded; games whose ESPN tip wallclock is more than 1.5 h
  away from market game_start_ts + 0.19 h are excluded (bad sync).
- Signal: for every ESPN play (state after the play, wallclock = running max), model probability of each side of each market (moneyline: wp.win_prob;
  total/spread: tm quantile-table distribution of final total/margin; 1H markets: exact after end-of-Q2 else model-free only if exact; exact rules: total already
  over the line, 1H settled, final play).  Signal fires if side prob >= p_min.  Signal time = play wallclock + d (d = 15 s).
- Order: buy that side; limit price = side probability - edge.  Fill = first real print in our direction (buying YES: tby=True print at yes_price; buying NO: tby=False
  print at 1 - yes_price) with ts >= signal second + 1, within TTL = 20 s, price <= limit.  Size = min($50 / price, 50% of that print's size).  One fill per market-side (max_fills=1),
  each print used once.  Only fills before the game's last ESPN play are primary ('pre_only'); post-buzzer fills are reported separately.
- Fee per share = fee_rate * p * (1-p) using **each market's own fee_rate column (NaN -> 0)** on HOLD; flat 0.05 and 0.03 rows are in the stress table.
- Hold to resolution (yes_final).
- Configs:
  - C1_LOCK_NONML: types total, spread, 1h_moneyline, 1h_spread, 1h_total; p_min 0.97; edge 0.01
  - C2_LOCK_ALL: types moneyline, spread, total, 1h_moneyline, 1h_spread, 1h_total; p_min 0.95; edge 0.02
  - C3_EXACT: same six types; exact_only (model-free settled states); p_min 0.99; edge 0.005
- Stake rule for the compounding sim: stake = min(f * equity, cash, 50% of printed size <= limit in a 10 s sweep window); **f = 0.25** (chosen on DEV);
  positions settle at last ESPN play + 600 s; same-game bets settle together; start bankrolls $100 / $1k / $10k.
- Pass bar (PREREG): Sharpe(sqrt200) >= 5 daily, game-clustered t >= 3, >= 0.5 c/share net, positive at +1c slip, positive ex-top-10 games, positive at d=30 s, beats random-side and favourite placebos.
  Target not met on DEV/VAL: 20%/day compounding (best 3.7-5.4%/day at $100).

## Reference results (not used for any HOLD decision)
DEV: C1 620 trades / 4.72 c/sh / Sharpe 11.5; C2 719 / 8.24 / 8.15; C3 610 / 2.19 / 12.0.
VAL: C1 1370 / 3.48 / 7.46; C2 1208 / 4.51 / 7.17; C3 345 / 2.58 / 9.13.

## Files and SHA256 (verified by run_hold.py before running)
| file | sha256 |
|---|---|
| `src/strat/analysis.py` | `27b58f6af6ad7d5b1863de156fdce6cde4276cf0a33116abaaa8f8d43f9f79f8` |
| `src/strat/common.py` | `e459efe02956c75847120b59701dfb14c4d56d0fa864ccf03fcca586dc726d84` |
| `src/strat/compound.py` | `617e734c80c03fa4d0af0fbc7ff2815083210d3d6a62de2fdf126f2490621536` |
| `src/strat/engine.py` | `d509b9ee372157af604edb68d00075d9f5adc4911b9efa1590b0a3848692485b` |
| `src/strat/evalfrozen.py` | `295c9b0486944b73db3ac9ed5117bdc8d9705f03025b25d5c0aa9b004b009d1d` |
| `src/strat/frozen.py` | `bca655466eecd864fe6518563a7fe2f329c9e7ffa16979dbf3664c2580d29f41` |
| `src/strat/ideas.py` | `692232a9ba37a6b5ab74716d758765864d446a0559be19c6d1bee077598e2167` |
| `src/strat/placebo.py` | `06e5d932f52cadd777997bd9c0de27ea48ef6d0a9452eceb432f9b9f3e32c28b` |
| `src/strat/props.py` | `3442390b9821c41c0c8b75a2615e47cfa112c33a77250847748fb94151c0433a` |
| `src/strat/run_dev.py` | `efc12ddf7c3248e953d6625ae68ba255668a7e65bfa7033a8b4724f9c6d29ecf` |
| `src/strat/run_hold.py` | `5ce3a561bdac91ff6ba624a2599514d130636e8b2e14c71bbce7eda951338de8` |
| `src/strat/run_val.py` | `1068eff18bd2373bf0766544a8c4ab0923f4840a22d1e148e548a53ec3862890` |
| `src/strat/states.py` | `623ce52af1dc0c37c3a42bd67cc61f05264ac8cb78cf58bf92c7c7cc1906307b` |
| `src/strat/strategy.py` | `0733358bbbe8ec49b5153977db679bc4e7eb65eb6480676519f2d565d6b9fa87` |
| `src/strat/world.py` | `c1938bdd9423587bb7bc5287ae7e6d1a7fc75edffb88be989737fccf63cff350` |
| `src/espn/wp.py` | `796e68919fbf41d3f3d4932bc83fedf9ed825c1abe78b169dfdd98c13e463c7d` |
| `src/espn/tm.py` | `32775a682ce60d3a52df7e41d03389eab1a7c20b65b9eb77b524e6cead523495` |
| `src/espn/params/wp_params.json` | `7a841a4d86e2e9e55905bb86156aca74e5e11ee38e38dd7a1393149af3277652` |
| `src/espn/params/tm_models.pkl` | `8988706bdeb16674d5007374284090014400c0a167a70f0778778896f78a3b84` |

(`results/strat/FROZEN_HASHES.json` stores the sha256 of this spec file and the same file hashes; run_hold.py refuses to run on any mismatch,
and refuses if results/strat/HOLD_RESULT.md already exists.)

## HOLD command (run ONCE, by the owner)
```
cd /home/user/nba && python3 src/strat/run_hold.py --confirm-hold
```
Writes results/strat/HOLD_RESULT.md (summary), HOLD_tables.md (stress incl. d=5/30/60, flat fee 0.05/0.03, slip +1c/+2c, cap $10/$200, TTL; by type; by month;
post-buzzer split; placebos; compounding at $100/$1k/$10k; hand-checks), hold_headline.json, hold_fills_*.csv, hold_equity.png.
The unrun code path was verified with `python3 src/strat/run_hold.py --selftest DEV` (reproduces run_dev numbers exactly).
