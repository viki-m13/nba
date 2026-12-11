#!/usr/bin/env python3
"""Hand-check 3 walk-forward d=22 trades end to end: ESPN play -> signal -> independent first-print scan of the raw fills -> outcome from the ESPN final / 1H score (not Gamma)."""
import sys, json
for p in ("src/exec", "src/strat", "src/espn", "src/totals"): sys.path.insert(0, "/home/user/nba/" + p)
import numpy as np, pandas as pd
import sims as SM
R = "/home/user/nba/results/totals"; T = "/home/user/nbadata/totals"
t = pd.read_csv(f"{R}/wf_trades_d22.csv"); m = pd.read_parquet(f"{T}/markets.parquet").set_index("market_id"); S = pd.read_parquet(f"{T}/states.parquet")
f = pd.read_parquet(f"{T}/fills.parquet"); rng = np.random.default_rng(5); out = []
picks = []
for typ, extra in (("total", t.exact == False), ("total", t.exact == True), ("1h_total", t.exact == True)):
    x = t[(t.typ == typ) & extra & (t.price > 0.5)]
    if len(x): picks.append(x.sample(1, random_state=int(rng.integers(1e6))).iloc[0])
for r in picks:
    mk = m.loc[int(r.market_id)]; st = S.iloc[int(r.si)] if False else None
    gS = S[S.espn_id.astype(str) == str(r.espn_id)].reset_index(drop=True)
    # state row used: the play whose wallclock + d + N + D is the signal
    cand = gS[gS.wc + 22 + int(r.D) <= r.sig_ts]; st = cand.iloc[-1] if len(cand) else gS.iloc[0]
    fin_total = int(gS.cur_total.max()); h1 = gS.h1_total.iloc[0]
    truth_x = fin_total if mk.market_type == "total" else h1
    over = float(truth_x > mk.line); bought_yes = bool(r.side == 1); outcome_espn = over if bought_yes else 1 - over
    side_dir = bool(r.side == 1)
    raw = f[(f.market_id == int(r.market_id)) & (f.ts >= r.sig_ts + 1) & (f.tby == side_dir) & (f.maker_id != f.taker_id)].copy()
    raw["px"] = np.where(side_dir, raw.yes_price, 1 - raw.yes_price); raw = raw[raw.px > 0.02].sort_values("ts", kind="stable")
    ff = raw.head(1)
    tape = f[(f.market_id == int(r.market_id)) & (f.ts >= r.fill_ts - 3) & (f.ts <= r.fill_ts + 3)][["ts", "yes_price", "size", "tby"]]
    ply = gS[(gS.seq >= st.seq - 1) & (gS.seq <= st.seq + 1)][["seq", "period", "clock_s", "home_score", "away_score", "cur_total", "wc", "type_text"]]
    info = dict(cfg=r.cfg, month=r.month, day=r.day, slug=mk.slug, type=r.typ, line=float(mk.line), side="OVER/YES" if bought_yes else "UNDER/NO", exact_lock=bool(r.exact),
                p_model=round(float(r.p_side), 4), limit=round(float(r.limit), 4), tick=float(mk.tick_size), platform_delay_D=int(r.D), espn_play_wallclock=int(st.wc),
                signal_ts=int(r.sig_ts), signal_minus_play=int(r.sig_ts - st.wc), fill_ts=int(r.fill_ts), fill_minus_signal=int(r.fill_ts - r.sig_ts), fill_px=round(float(r.price), 4),
                print_size=float(r.psize), shares_at_50usd_cap=round(float(r.shares), 2), espn_final_total=fin_total, espn_1h_total=float(h1), market_resolved_yes=float(mk.yes_final),
                outcome_from_espn=outcome_espn, outcome_in_trade_table=float(r.outcome), game_last_play_wc=int(r.end), pre_buzzer=bool(r.fill_ts < r.end),
                pnl_after_fee_slip=round(float(r.pnl), 3),
                independent_first_print=dict(ts=int(ff.ts.iloc[0]) if len(ff) else None, px=round(float(ff.px.iloc[0]), 4) if len(ff) else None,
                                              matches=bool(len(ff) and int(ff.ts.iloc[0]) == int(r.fill_ts) and abs(float(ff.px.iloc[0]) - float(r.price)) < 1e-5)))
    out.append("```\n" + json.dumps(info, indent=1, default=str) + "\nESPN plays around the signalling play:\n" + ply.to_string() + "\nraw tape +-3 s of the fill (yes_price, tby=taker bought YES-equivalent):\n" + tape.to_string() + "\n```")
open(f"{R}/handchecks.md", "w").write("# Hand-checks (3 walk-forward d=22 trades)\n\n" + "\n\n".join(out)); print("\n".join(out)[:6000])
