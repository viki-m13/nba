# Hand-checks (3 walk-forward d=22 trades)

```
{
 "cfg": "T_p0.97_e0.01_s0",
 "month": "2025-12",
 "day": "2025-12-29",
 "slug": "nba-den-mia-2025-12-29-total-244pt5",
 "type": "total",
 "line": 244.5,
 "side": "OVER/YES",
 "exact_lock": false,
 "p_model": 0.9915,
 "limit": 0.981,
 "tick": 0.001,
 "platform_delay_D": 3,
 "espn_play_wallclock": 1767061086,
 "signal_ts": 1767061111,
 "signal_minus_play": 25,
 "fill_ts": 1767061113,
 "fill_minus_signal": 2,
 "fill_px": 0.98,
 "print_size": 998.31,
 "shares_at_50usd_cap": 50.76,
 "espn_final_total": 270,
 "espn_1h_total": 126.0,
 "market_resolved_yes": 1.0,
 "outcome_from_espn": 1.0,
 "outcome_in_trade_table": 1.0,
 "game_last_play_wc": 1767062912,
 "pre_buzzer": true,
 "pnl_after_fee_slip": 0.739,
 "independent_first_print": {
  "ts": 1767061113,
  "px": 0.98,
  "matches": true
 }
}
ESPN plays around the signalling play:
     seq  period  clock_s  home_score  away_score  cur_total          wc           type_text
336  336       4    701.0         110          99        209  1767061085   Defensive Rebound
337  337       4    698.0         112          99        211  1767061086  Running Layup Shot
338  338       4    694.0         112          99        211  1767061093  Personal Take Foul
raw tape +-3 s of the fill (yes_price, tby=taker bought YES-equivalent):
                ts  yes_price        size   tby
224398  1767061113       0.98  998.309998  True
224399  1767061113       0.98    0.690000  True
```

```
{
 "cfg": "T_p0.99_e0.01_s0",
 "month": "2026-01",
 "day": "2026-01-19",
 "slug": "nba-okc-cle-2026-01-19-total-235pt5",
 "type": "total",
 "line": 235.5,
 "side": "OVER/YES",
 "exact_lock": true,
 "p_model": 1.0,
 "limit": 0.99,
 "tick": 0.001,
 "platform_delay_D": 3,
 "espn_play_wallclock": 1768860360,
 "signal_ts": 1768860385,
 "signal_minus_play": 25,
 "fill_ts": 1768860388,
 "fill_minus_signal": 3,
 "fill_px": 0.84,
 "print_size": 47.5,
 "shares_at_50usd_cap": 23.75,
 "espn_final_total": 240,
 "espn_1h_total": 117.0,
 "market_resolved_yes": 1.0,
 "outcome_from_espn": 1.0,
 "outcome_in_trade_table": 1.0,
 "game_last_play_wc": 1768860447,
 "pre_buzzer": true,
 "pnl_after_fee_slip": 3.588,
 "independent_first_print": {
  "ts": 1768860388,
  "px": 0.84,
  "matches": true
 }
}
ESPN plays around the signalling play:
     seq  period  clock_s  home_score  away_score  cur_total          wc             type_text
510  510       4     46.1         101         133        234  1768860349  Turnaround Jump Shot
511  511       4     38.7         104         133        237  1768860360             Jump Shot
512  512       4     31.0         104         136        240  1768860370      Pullup Jump Shot
raw tape +-3 s of the fill (yes_price, tby=taker bought YES-equivalent):
                ts  yes_price  size   tby
442531  1768860388       0.84  47.5  True
```

```
{
 "cfg": "T_p0.99_e0.01_s0",
 "month": "2026-03",
 "day": "2026-03-06",
 "slug": "nba-ind-lal-2026-03-06-1h-total-115pt5",
 "type": "1h_total",
 "line": 115.5,
 "side": "UNDER/NO",
 "exact_lock": true,
 "p_model": 1.0,
 "limit": 0.99,
 "tick": 0.001,
 "platform_delay_D": 3,
 "espn_play_wallclock": 1772858242,
 "signal_ts": 1772858267,
 "signal_minus_play": 25,
 "fill_ts": 1772858269,
 "fill_minus_signal": 2,
 "fill_px": 0.96,
 "print_size": 115.0,
 "shares_at_50usd_cap": 51.81,
 "espn_final_total": 245,
 "espn_1h_total": 115.0,
 "market_resolved_yes": 0.0,
 "outcome_from_espn": 1.0,
 "outcome_in_trade_table": 1.0,
 "game_last_play_wc": 1772862871,
 "pre_buzzer": true,
 "pnl_after_fee_slip": 1.761,
 "independent_first_print": {
  "ts": 1772858269,
  "px": 0.96,
  "matches": true
 }
}
ESPN plays around the signalling play:
     seq  period  clock_s  home_score  away_score  cur_total          wc          type_text
236  236       2      0.1          64          51        115  1772858237  Offensive Rebound
237  237       2      0.0          64          51        115  1772858242         End Period
238  238       3    720.0          64          51        115  1772859133       Substitution
raw tape +-3 s of the fill (yes_price, tby=taker bought YES-equivalent):
                 ts  yes_price        size    tby
1046675  1772858271       0.04    5.000000  False
1046676  1772858269       0.04  115.000000  False
1046677  1772858269       0.04   25.520824  False
```