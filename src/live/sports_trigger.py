#!/usr/bin/env python3
"""Offline replay of the corrected paper trader triggered by (a) Polymarket sports-WS messages and (b) ESPN plays (same machinery),
using recorded top-of-book (tob) for the asks.  Paper only.  Writes results/live/SPORTS_TRIGGER.md"""
import json, math, re, numpy as np, pandas as pd, collections
from analyze import *
import espn_live as E, states as ST, tm as TM

CFG = {"C1": dict(types={"total", "spread", "1h_moneyline", "1h_spread", "1h_total"}, pmin=0.97, edge=0.01, exact=False),
       "C2": dict(types={"moneyline", "spread", "total", "1h_moneyline", "1h_spread", "1h_total"}, pmin=0.95, edge=0.02, exact=False),
       "C3": dict(types={"moneyline", "spread", "total", "1h_moneyline", "1h_spread", "1h_total"}, pmin=0.99, edge=0.005, exact=True)}
OFFS = [0, 250, 1000]
CLKDIFF = []
W = World(); res = W.resolution(); W._mk_ti()
rs = restart_times()
ESPN = jl("espn"); ESPN = pd.DataFrame(ESPN)
SP = pd.DataFrame([dict(recv=int(l.split("\t", 1)[0]), **json.loads(l.split("\t", 1)[1])) for l in read_stream("sports")]).sort_values("recv")
H1DONE = {"End Q2", "HT", "Q3", "End Q3", "Q4", "End Q4", "OT", "End OT", "FT", "VFT"}

def clock_s(x):
    try:
        m, s = x.split(":"); return int(m) * 60 + float(s)
    except Exception: return None

def sec_left(period, clk):
    if period in ("Q1", "Q2", "Q3", "Q4"):
        n = int(period[1]); return (4 - n) * 720 + (clk if clk is not None else 0.0), n
    if period == "OT": return (clk if clk is not None else 0.0), 5
    if period == "HT": return 1440.0, 2   # halftime: 1440 s of regulation left
    m = re.match(r"End Q(\d)", period or "")
    if m: n = int(m.group(1)); return (4 - n) * 720.0, n
    if period == "End OT": return 0.0, 5
    return 0.0, 4

def build_game(g):
    j, *_ = E.fetch_summary(g["espn_id"]); S = E.build_S(j, g)
    return S

def make_rows(g, S, ev, trigger):
    """ev: DataFrame of trigger events with columns t, period(str), clk, h, a, final (bool).  Returns synthetic state frame."""
    rows = []
    wc = S.wallclock_ms.values
    h1m = S[S.period == 2].margin.iloc[-1] if (S.period == 2).any() else np.nan
    h1t = S[S.period == 2].cur_total.iloc[-1] if (S.period == 2).any() else np.nan
    for r in ev.itertuples():
        i = int(np.searchsorted(wc + 35000, r.t, side="right") - 1)   # latest ESPN play we would plausibly have by then
        b = S.iloc[max(i, 0)]
        t_left, per = sec_left(r.period, r.clk)
        el = 2880 - t_left if per <= 4 else 2880 + (per - 5) * 300 + (300 - t_left)
        done = r.period in H1DONE
        rows.append(dict(espn_id=str(g["espn_id"]), period=per, t=t_left, game_sec_elapsed=el, home_score=r.h, away_score=r.a, margin=r.h - r.a, cur_total=r.h + r.a,
                         poss_home=0, poss_pending=False, ft_owed=0, home_pf=b.home_pf, away_pf=b.away_pf, p0=g["p0"], pre_total=g["pre_total"],
                         rec_pts=b.rec_pts, rec_secs=b.rec_secs, is_last=bool(r.final), h1_done=done, h1_margin=h1m if done else np.nan, h1_total=h1t if done else np.nan,
                         trig_t=int(r.t), trig_desc=f"{r.period} {r.clk} {r.h}-{r.a}"))
    return pd.DataFrame(rows)

def to_fill(tok, T, off, limit, rate):
    st = W.state_at(tok, T + off)
    if st is None or st[2] is None or (isinstance(st[2], float) and math.isnan(st[2])): return None
    ask, asz = float(st[2]), float(st[3])
    if ask > limit + 1e-9: return dict(ask=ask, sh=0.0)
    sh = min(asz, CAP / ask)
    return dict(ask=ask, sh=sh, cost=sh * ask, fee=sh * fee_ps(ask, rate), asz=asz)

def run(trigger):
    out = []
    M = TM.load()
    for g in W.games:
        S = build_game(g)
        if S is None: continue
        if trigger == "sports":
            d = SP[SP.gameId == g["poly_game_id"]].copy()
            if d.empty: continue
            d = d[~d.recv.apply(lambda t: any(r <= t < r + 20000 for r in rs))]   # skip the connect-time state dump
            sc = d.score.str.split("-", expand=True).astype(int); d["x"] = sc[0]; d["y"] = sc[1]
            pairs = set(zip(S.home_score.astype(int), S.away_score.astype(int)))
            o1 = sum((a, b) in pairs for a, b in zip(d.x, d.y)); o2 = sum((b, a) in pairs for a, b in zip(d.x, d.y))
            hm, aw = (d.x, d.y) if o1 >= o2 else (d.y, d.x)
            ev = pd.DataFrame(dict(t=d.recv.values, period=d.period.values, clk=[clock_s(x) for x in d.elapsed], h=hm.values, a=aw.values,
                                   final=(d.status.isin(["Final", "F/OT"]) | d.ended).values))
            ev = ev[~((ev.period.isin(["Q1", "Q2", "Q3", "Q4", "OT"])) & ev.clk.isna())]
        else:
            e = ESPN[(ESPN.game == g["slug"]) & (~ESPN.backfill.fillna(False))]
            e = e[~first_mask(e)]
            e = e.drop_duplicates("ord"); 
            Sx = S.set_index("ord", drop=False).reindex(e.ord.values)
            per = Sx.period.values
            ev = pd.DataFrame(dict(t=e.recv.values, period=[("Q%d" % p if p <= 4 else "OT") for p in per], clk=Sx.clock_s.values, h=Sx.home_score.values, a=Sx.away_score.values, final=Sx.is_last.values))
        ev = ev[ev.clk.notna() & ev.h.notna()] if trigger != "sports" else ev
        if ev.empty: continue
        if trigger == "sports":
            for r in ev[ev.period.isin(["Q1", "Q2", "Q3", "Q4"])].itertuples():
                pn = int(r.period[1]); c = S[(S.period == pn) & (S.home_score == r.h) & (S.away_score == r.a)].clock_s
                if len(c) and r.clk is not None: CLKDIFF.append(float(np.min(np.abs(c.values - r.clk))))
        R_ = make_rows(g, S, ev, trigger)
        mk = pd.DataFrame([dict(market_id=m["market_id"], market_type=m["market_type"], line=m["line"], yes_team=m["yes_team"], home=g["home"], espn_event_id=str(g["espn_id"])) for m in g["markets"]])
        # panel on the synthetic frame
        P = ST.build_panel(mk, R_)
        P = P[P.p.notna()]
        P["pside"] = P.p
        mkd = {m["market_id"]: m for m in g["markets"]}
        for r in P.itertuples():
            m = mkd[int(r.market_id)]; row = R_.iloc[int(r.si)]
            for side, pr in ((0, r.p), (1, 1 - r.p)):
                for cfg, c in CFG.items():
                    if m["market_type"] not in c["types"] or pr < c["pmin"] - 1e-12 or (c["exact"] and not r.exact): continue
                    tok = m["yes_token"] if side == 0 else m["no_token"]; limit = min(pr - c["edge"], 0.99)
                    rec = dict(cfg=cfg, game=g["slug"], market_id=int(r.market_id), mtype=m["market_type"], line=m["line"], side=side, T=int(row.trig_t), p=float(pr), exact=bool(r.exact), limit=limit, desc=row.trig_desc, tok=tok, q=m["question"])
                    ok = False
                    for off in OFFS:
                        f = to_fill(tok, row.trig_t, off, limit, m["fee_rate"])
                        if f is None: continue
                        rec[f"ask{off}"] = f["ask"]; rec[f"sh{off}"] = f["sh"]; rec[f"cost{off}"] = f.get("cost", 0); rec[f"fee{off}"] = f.get("fee", 0); rec[f"asz{off}"] = f.get("asz", np.nan)
                    out.append(rec)
        print(trigger, g["slug"], len(ev), len(out), flush=True)
    D = pd.DataFrame(out)
    D["yes_final"] = D.market_id.map(res); D["win"] = np.where(D.side == 0, D.yes_final, 1 - D.yes_final)
    return D

def summarize(D, label):
    rows = []; fills = {}
    for cfg in CFG:
        for off in OFFS:
            d = D[(D.cfg == cfg) & (D[f"sh{off}"] > 0)].sort_values("T").drop_duplicates(["market_id", "side"])
            d = d[d.win.notna()]; sh = d[f"sh{off}"]; pnl = sh * d.win - d[f"cost{off}"] - d[f"fee{off}"]
            fills[(cfg, off)] = d.assign(pnl=pnl)
            rows.append(dict(trigger=label, cfg=cfg, delay_ms=off, signals=int((D.cfg == cfg).sum()), fills=len(d), usd=d[f"cost{off}"].sum(), avg_px=(d[f"cost{off}"].sum() / sh.sum()) if sh.sum() else np.nan,
                             win_rate=d.win.mean() if len(d) else np.nan, pnl_usd=pnl.sum(), cents_per_share_net=100 * pnl.sum() / sh.sum() if sh.sum() else np.nan))
    return pd.DataFrame(rows), fills

if __name__ == "__main__":
    # sanity: sports clock vs ESPN clock
    s = "# Corrected paper trader triggered by the Polymarket sports WS (replay on recorded data)\n\n"
    DS = run("sports"); DE = run("espn")
    TS, FS = summarize(DS, "sports WS"); TE, FE = summarize(DE, "ESPN poll")
    DS.to_csv(f"{RES}/sports_trigger_signals.csv", index=False); DE.to_csv(f"{RES}/espn_replay_signals.csv", index=False)
    s += f"Sanity check of the sports-feed clock (`elapsed` = time left in the period): for {len(CLKDIFF)} messages whose (period, score) matches ESPN plays, median |sports clock - nearest matching ESPN play clock| = {np.median(CLKDIFF):.1f} s, p90 = {np.quantile(CLKDIFF, .9):.1f} s.\n\n"
    s += ("Method: states are rebuilt offline at the recorded receive time of each trigger. **Sports trigger**: every NBA message of wss://sports-api.polymarket.com/ws (score `a-b` oriented to home-away by matching ESPN, period, game clock in `elapsed`; "
          "messages in the first 20 s after each recorder (re)start are skipped = connect-time state dump).  The sports feed has no possession/free-throw info, so possession, pending-rebound and free-throws-owed are set neutral (0); team fouls and recent-scoring pace come from the latest ESPN play (assumed available ESPN-recv-lag ~35 s earlier than the trigger); "
          "1H-settled states use the period flag from the sports feed (End Q2/HT/Q3...) and the true 1H score.  **ESPN trigger** (comparison, same machinery/fill model): our recorded ESPN receive times and the exact ESPN state.  "
          "Models, thresholds, edges and fee are the frozen C1/C2/C3 rules.  Fill model: best ask from the recorded top-of-book at trigger time + delay, limit = p - edge (cap 0.99), size = min(top-level size, $50/ask) - top level only (deeper levels were not reconstructable for all of the night, so fills are conservative in size), fee = shares*rate*p*(1-p), one fill per market-side per config/delay, hold to resolution (Gamma outcomes).\n\n")
    s += md_table(pd.concat([TS, TE]).reset_index(drop=True)) + "\n"
    # hand check 3 C1 sports fills
    d = FS[("C1", 0)]
    s += "### Hand-check of 3 sports-triggered C1 fills (delay 0)\n\n"
    pick = pd.concat([d[d.mtype == "total"].head(1), d[d.mtype == "spread"].head(1), d.head(3)]).drop_duplicates(["market_id", "side"]).head(3)
    for r in pick.itertuples():
        mk = W.mk[r.market_id]; tok = mk["yes_token"] if r.side == 0 else mk["no_token"]
        s += (f"- {r.game}: **{r.q}** (YES='{mk['yes_outcome']}', NO='{mk['no_outcome']}').  Sports message {r.desc} (home-away) at {pd.to_datetime(r.T, unit='ms').strftime('%H:%M:%S.%f')[:-3]} UTC -> model P(side)={r.p:.3f}, side={'YES' if r.side == 0 else 'NO'} token (matches market: {r.tok == tok}), limit {r.limit:.3f}; "
              f"recorded best ask {r.ask0:.3f} x {r.asz0:.0f} -> paper fill {r.sh0:.1f} sh = ${r.cost0:.2f} + fee ${r.fee0:.3f}; Gamma yes_final={r.yes_final} -> side {'WON' if r.win == 1 else 'LOST'}, P&L ${r.pnl:.2f}.\n")
    s += "\n"
    open(f"{RES}/SPORTS_TRIGGER.md", "w").write(s); print(s)
