# MIDDLE STRATEGY - PRE-REGISTRATION (written 2026-12-10 BEFORE any P&L was computed; changes go to DEVIATIONS.md)

**What was looked at before this spec (descriptive only, DEV rows, no P&L, no price-vs-outcome statistic):** counts of in-game prints per rung
(median total rung: ~17 in-game prints; ~135 per game across ~5 total rungs; spread rungs ~30; moneylines ~2,700 per game), the market schema, and a
data-orientation check on DEV (score "a-b" = away-home; spread/total/ML `yes_final` reproduce 100% from `final_score`). Nothing else.

## 0. Honesty frame
* Data = Polymarket prints only (+ market metadata: line, YES team, game_start_ts, fee_rate, yes_final used ONLY to settle). No ESPN, no game model.
* DEV = game dates 2025-10-21..2025-12-31 (all tuning, <= 30 configs counted by `src/middle/budget.py` -> `results/middle/dev_configs.csv`, hard stop at 30).
* VAL = 2026-01-01..2026-02-28: <= 3 configs, each tested ONCE.
* Walk-forward over months 2025-11..2026-12 (monthly re-selection from earlier months only). **2026-03..2026-12 (HOLD) was already used for another NBA
  strategy test; it has NOT been used for this strategy.** 2025-11/12 are inside DEV (the config pool was designed there), 2026-01/02 are VAL months (used once for the
  <=3 chosen configs, but the walk-forward re-runs the whole pool on them), so only 2026-03..12 is "fresh" for this strategy's design. Reported separately.
* No HOLD data is touched by any tuning code (`dev` runner loads only the DEV world).

## 1. Ladders and tokens (pure arithmetic, no game model)
Margin ladder x = home margin: moneyline = rung c=0 ("x>0" is home-win); spread rung "home YES, line l": event x > -l (c=-l, Up token = YES);
"away YES, line l": event x < l, i.e. Up token (x>c, c=l) = NO. Total ladder: Over L = "T > L" (Up = YES, c=L). Rungs with equal c are never paired.
Up(c) pays 1 iff X>c, Down(c) pays 1 iff X<=c.  **Middle** = Up(c1) + Down(c2), c1<c2: payoff >= $1 in every state, $2 iff c1 < X < c2 (X = total or home margin).
Pairs only within one game and one ladder (T-ladder; M-ladder = spreads + moneyline). 1h/q/prop markets are not used.

## 2. Fill model (honest, real prints only; identical for all strategies)
* A leg decided by the print at time T is submitted at t_dec = T + d (d=2 s headline; {1,2,5} stress). It fills on the FIRST print of the needed direction with
  ts in (t_dec, t_dec+10 s] (strictly after t_dec), print price <= limit (buys), at that print's price, shares = min($50/px_eff, 0.5*print size), requiring >= 5 shares
  (a print with 0.5*size<5 is skipped). Buy direction = taker-bought-that-token prints (Tape semantics of src/strat/engine.py, wash rows removed). Slippage stress adds
  s to buy price (subtracts from sell price) and shares use px_eff.
* Sells (exits) of a held token fill on the first print in the opposite direction (taker bought the complement) strictly after t_dec at sell price = 1 - complement tape price
  >= limit, shares sold = min(held, 0.5*size) (>=5 shares), repeated until fully sold; exit orders are re-posted every TTL (equivalent to no TTL), up to 20 prints.
* Fee per leg (buy or sell) = shares * max(market fee_rate (NaN->0), 0.03) * p(1-p), p = leg price.
* Entry-leg price band: fill price in [0.05, 0.95]. Trading window: trigger ts in [game_start_ts, game_start_ts+3.5h]. Max 6 packages/game, 300 s cooldown per rung (B/C) /
  120 s per rung pair (A). Positions not exited are held to resolution (yes_final). A package = leg 1 (+ leg 2 / exit). Per-package P&L = sum of leg P&Ls (a one-legged
  package keeps its single leg's outcome - partial-pair risk is in the result).
* Leg 2 sized to leg-1 shares: shares2 = min(shares1, $50/px, 0.5*size) (>=5); a smaller hedge leaves the rest of leg 1 unhedged ("partial").
* Information at a trigger = prints with ts <= T only. Outcomes used only at settlement.

## 3. Strategies
**S-A static (A).** On each print (T, rung r, token tau, tape price p) of a non-ML rung in the window: partner = a different rung r' of the same ladder with the
opposite role/ordering (tau=Up(c) -> Down(c'>c); tau=Down(c) -> Up(c'<c)) whose last print of the partner token is <= 30 s old (ML rungs allowed as partners on ladder M),
price p'. total = p + p' + fee(p)+fee(p'). Pick the min-total partner. Fire both legs simultaneously at T+d if total <= 1 + e, with limits quote + slack/2 (slack = 1+e-total), so combined
fill cost <= 1+e. e = 0 ("lock") or e = clip(Pm_impl - 0.01, 0, 0.04) ("ev"), Pm_impl = q_up(c1)-q_up(c2) from the last prints (any side, <=120 s) of the two rungs.
Legs fill independently; one-legged results count. No further action (hold).
**S-B dynamic, legging in (B).** Trigger: print on non-ML rung with up-probability q_T (q = yes_price if Up=YES else 1-yes_price); q_ref = up-prob of the rung's last print with ts<=T-W, W=120 s, age<=600 s;
move = q_T-q_ref, |move| >= J (0.06). Leg 1 = fade (token opposite to the move: buy Down after an up-move) or follow (same direction). est price = trigger print price if it is that token's
print else 1 - print tape price; limit1 = est + 0.01. After the leg-1 fill at F: search leg 2 over partner tokens (as in A) in (F, F+H] (H=900 s): a print u with a1+fee1+u+fee(u) <= 1+eps
triggers leg 2 (limit2 = min(u+0.01, largest price keeping cost <= 1+eps)); fails -> next trigger (one outstanding order at a time, <=30 tries). eps=0 means net-of-fee locked (>= $1 incl. fees; eps>0 allows slightly
above $1 for the free-middle lottery). If leg 2 never fills by F+H: "hold" (to resolution) or "exit" (sell leg 1 on real opposite prints from F+H+d, limit 0).
**S-C variants (C).** ML-led stale-quote middles (ladder M only): for a non-ML spread print at T with previous rung print at T_prev (60..900 s earlier): dML = q_ML(T)-q_ML(T_prev), q_ML = up-prob of the last ML print (any side) at
or before the time, age<=60 s. expected rung shift = dML * q(1-q)/(qML(1-qML)) (q = rung q_ref); trigger if |dML| >= J_L=0.06, |expected| >= 0.03 and the rung's own move m satisfies m*sign(dML) <= 0.4*|expected| (still stale).
Leg 1 = token in the direction of dML, est price = the stale print's token price, limit1 = est+0.01. Leg 2 / exit logic as in B. Options: exit at H, take-profit tp=0.04 (resting sell at a1+tp, whichever of leg 2/tp fills first, else
hold/exit at H), ML as partner on/off.

## 4. Config budget (<=30 counted). Round 1 (12): SA_lock_T, SA_lock_M, SA_ev_T, SA_ev_M, SB_fade_T, SB_follow_T, SB_fade_M, SB_follow_M, SC_ml_hold, SC_ml_exit, SC_ml_tp, SC_ml_noMLpartner.
Round 2 (<=12 more): one-parameter neighbours (J 0.10, eps 0.02, H 300/1800, exit) of the best round-1 configs. Rest reserved. Every config evaluated on DEV is logged; none is hidden.
**Selection of <=3 for VAL:** rank DEV configs with >=100 packages by DEV daily Sharpe (x sqrt200, zero-filled over DEV game days) under conservative fees (headline d=2, no slippage); take the top 3 with at most 1 per
strategy letter if available else next best. If no config has positive DEV P&L this is stated and the top-3 are still tested once on VAL (to report, not to deploy).
**Walk-forward:** pool = all logged DEV configs; for test month M choose the config with the highest expanding-window daily Sharpe over months < M (zero-filled over game days), eligible if >= 30 packages and P&L > 0, else flat. First test month 2025-11.

## 5. Placebos, stress, statistics (for chosen configs; not counted as tuning)
Placebos: (P1) random leg-2 timing (random time in (F,F+H], random valid partner, limit = last partner quote +0.01, no cost condition); (P2) leg 1 only (hold to resolution);
(P3) same rules with partner rungs from a random OTHER game (same split, same ladder, game-relative time aligned). Stress: d in {1,2,5}; slippage +0.5/+1/+2c per leg; drop all prints with price <=0.02 or >=0.98 (either token <= $0.02);
P&L without the 10 best games. Stats: daily Sharpe (zero-filled over game days) x sqrt(200); game-clustered t over all games of the split (zero-filled); cents per $ of capital (pnl / sum of leg costs); packages/day; $/day at $50 cap;
lock rate (packages with leg 2 filled and >= leg-1 shares hedged) vs one-legged; P(middle hit) realised vs ladder-implied; capital lock-up (fill->settle, settle = last print of the game's markets + 600 s); compounding from $100/$1k/$10k at f=0.25 with
package scale lambda = min(f*equity/(shares1*$1), cash/(shares1*$1), min_leg(0.5*size/shares)). 3 hand-checked packages are printed with raw fill rows.
