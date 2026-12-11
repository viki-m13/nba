# Corrected paper trader triggered by the Polymarket sports WS (replay on recorded data)

Sanity check of the sports-feed clock (`elapsed` = time left in the period): for 3053 messages whose (period, score) matches ESPN plays, median |sports clock - nearest matching ESPN play clock| = 3.0 s, p90 = 9.0 s.

Method: states are rebuilt offline at the recorded receive time of each trigger. **Sports trigger**: every NBA message of wss://sports-api.polymarket.com/ws (score `a-b` oriented to home-away by matching ESPN, period, game clock in `elapsed`; messages in the first 20 s after each recorder (re)start are skipped = connect-time state dump).  The sports feed has no possession/free-throw info, so possession, pending-rebound and free-throws-owed are set neutral (0); team fouls and recent-scoring pace come from the latest ESPN play (assumed available ESPN-recv-lag ~35 s earlier than the trigger); 1H-settled states use the period flag from the sports feed (End Q2/HT/Q3...) and the true 1H score.  **ESPN trigger** (comparison, same machinery/fill model): our recorded ESPN receive times and the exact ESPN state.  Models, thresholds, edges and fee are the frozen C1/C2/C3 rules.  Fill model: best ask from the recorded top-of-book at trigger time + delay, limit = p - edge (cap 0.99), size = min(top-level size, $50/ask) - top level only (deeper levels were not reconstructable for all of the night, so fills are conservative in size), fee = shares*rate*p*(1-p), one fill per market-side per config/delay, hold to resolution (Gamma outcomes).

| trigger | cfg | delay_ms | signals | fills | usd | avg_px | win_rate | pnl_usd | cents_per_share_net |
|---|---|---|---|---|---|---|---|---|---|
| sports WS | C1 | 0 | 151518 | 103 | 4671.510 | 0.957 | 0.951 | -60.339 | -1.236 |
| sports WS | C1 | 250 | 151518 | 103 | 4632.785 | 0.956 | 0.951 | -57.150 | -1.180 |
| sports WS | C1 | 1000 | 151518 | 107 | 4794.976 | 0.957 | 0.953 | -56.564 | -1.129 |
| sports WS | C2 | 0 | 166381 | 131 | 5728.777 | 0.896 | 0.885 | -255.845 | -4.003 |
| sports WS | C2 | 250 | 166381 | 133 | 5781.933 | 0.921 | 0.887 | -260.082 | -4.143 |
| sports WS | C2 | 1000 | 166381 | 128 | 5531.764 | 0.853 | 0.898 | -219.942 | -3.392 |
| sports WS | C3 | 0 | 89922 | 0 | 0.000 | nan | nan | 0.000 | nan |
| sports WS | C3 | 250 | 89922 | 0 | 0.000 | nan | nan | 0.000 | nan |
| sports WS | C3 | 1000 | 89922 | 0 | 0.000 | nan | nan | 0.000 | nan |
| ESPN poll | C1 | 0 | 212243 | 115 | 5100.410 | 0.937 | 0.965 | 124.431 | 2.285 |
| ESPN poll | C1 | 250 | 212243 | 115 | 5082.198 | 0.936 | 0.965 | 128.342 | 2.363 |
| ESPN poll | C1 | 1000 | 212243 | 118 | 5231.406 | 0.935 | 0.966 | 144.255 | 2.577 |
| ESPN poll | C2 | 0 | 232978 | 142 | 6309.166 | 0.908 | 0.880 | -259.224 | -3.732 |
| ESPN poll | C2 | 250 | 232978 | 145 | 6393.510 | 0.908 | 0.883 | -260.368 | -3.699 |
| ESPN poll | C2 | 1000 | 232978 | 145 | 6348.123 | 0.906 | 0.890 | -180.656 | -2.578 |
| ESPN poll | C3 | 0 | 124394 | 6 | 256.128 | 0.642 | 1.000 | 140.022 | 35.114 |
| ESPN poll | C3 | 250 | 124394 | 6 | 244.128 | 0.631 | 1.000 | 139.944 | 36.191 |
| ESPN poll | C3 | 1000 | 124394 | 6 | 184.452 | 0.565 | 1.000 | 139.722 | 42.794 |

### Hand-check of 3 sports-triggered C1 fills (delay 0)

- nba-chi-orl-2026-12-10: **Bulls vs. Magic: O/U 237.5** (YES='Over', NO='Under').  Sports message Q3 124.0 73-76 (home-away) at 01:50:00.780 UTC -> model P(side)=0.972, side=NO token (matches market: True), limit 0.962; recorded best ask 0.960 x 479 -> paper fill 52.1 sh = $50.00 + fee $0.100; Gamma yes_final=0.0 -> side WON, P&L $1.98.
- nba-det-phi-2026-12-10: **Spread: 76ers (-2.5)** (YES='76ers', NO='Pistons').  Sports message Q4 659.0 73-92 (home-away) at 01:53:42.844 UTC -> model P(side)=0.990, side=NO token (matches market: True), limit 0.980; recorded best ask 0.977 x 1000 -> paper fill 51.2 sh = $50.00 + fee $0.058; Gamma yes_final=0.0 -> side WON, P&L $1.12.
- nba-chi-orl-2026-12-10: **Bulls vs. Magic: O/U 197.5** (YES='Over', NO='Under').  Sports message Q3 121.0 73-76 (home-away) at 01:50:12.706 UTC -> model P(side)=0.971, side=YES token (matches market: True), limit 0.961; recorded best ask 0.958 x 1000 -> paper fill 52.2 sh = $50.00 + fee $0.105; Gamma yes_final=1.0 -> side WON, P&L $2.09.



> Note: the full per-signal replay files (`sports_trigger_signals.csv`, `espn_replay_signals.csv`, 93 MB and 132 MB) are too large for the repo and are kept outside it with the raw recording.
