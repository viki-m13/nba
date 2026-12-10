"""Hand-check 3 random headline trades against the raw tape + ESPN plays (independent first-print scan)."""
import sys, json
sys.path.insert(0, "/home/user/nba/src/exec")
import numpy as np, pandas as pd
import xengine as X
import wfworld as WW
W = WW.load_all()
t = pd.read_csv("/home/user/nba/results/exec/headline_trades.csv")
rng = np.random.default_rng(11)
out = []
for typ, world in (("total", "VAL"), ("spread", "HOLD"), ("moneyline", "HOLD")):
    x = t[(t.typ == typ) & (t.world == world) & (t.price > 0.5)]
    r = x.sample(1, random_state=int(rng.integers(1e6))).iloc[0]
    w = W[r.world]; mk = w.m[w.m.market_id == r.market_id].iloc[0]
    st = w.S.iloc[int(r.si)]
    ff = w.f[(w.f.market_id == r.market_id) & (w.f.ts >= r.sig_ts + 1) & (w.f.tby == bool(r.side == 1)) & (w.f.maker_id != w.f.taker_id)].sort_values("ts").head(1)
    rawpx = float(ff.yes_price.iloc[0] if r.side == 1 else 1 - ff.yes_price.iloc[0])
    tp = w.f[(w.f.market_id == r.market_id) & (w.f.ts >= r.fill_ts - 3) & (w.f.ts <= r.fill_ts + 3)][["ts", "yes_price", "size", "tby"]]
    info = dict(cfg=r.cfg, world=r.world, day=r.day, type=r.typ, market_id=int(r.market_id), slug=str(mk.slug) if "slug" in mk.index else "", line=float(mk.line) if pd.notna(mk.line) else None,
                side="YES" if r.side == 1 else "NO", p_model=round(float(r.p_side), 4), limit=round(float(r.limit), 4), espn_play_wallclock=int(st.wc), platform_delay_D=int(r.D),
                d=1, signal_ts=int(r.sig_ts), signal_minus_play=int(r.sig_ts - st.wc), fill_ts=int(r.fill_ts), fill_minus_signal=int(r.fill_ts - r.sig_ts), fill_px=round(float(r.price), 4),
                print_size=float(r.psize), shares=float(r.shares), yes_final=float(mk.yes_final), pnl_headline=round(float(r.pnl), 3), game_last_play_wc=int(r.end), pre_buzzer=bool(r.fill_ts < r.end),
                tick=float(mk.tick_size), indep_first_print=dict(ts=int(ff.ts.iloc[0]), px=round(rawpx, 4), matches=bool(ff.ts.iloc[0] == r.fill_ts and abs(rawpx - r.price) < 1e-5)))
    nb = w.S[(w.S.espn_id.astype(str) == str(r.espn_id)) & (w.S.seq.between(st.seq - 1, st.seq + 1))][["seq", "period", "clock_s", "home_score", "away_score", "wc", "type_text"]]
    out.append("```\n" + json.dumps(info, indent=1, default=str) + "\nESPN plays seq-1..seq+1:\n" + nb.to_string() + "\nraw tape +-3s of fill (yes_price, tby=taker bought YES-equivalent):\n" + tp.to_string() + "\n```\n")
open("/home/user/nba/results/exec/handchecks.md", "w").write("\n".join(out))
print("\n".join(out))
