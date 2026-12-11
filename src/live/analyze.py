#!/usr/bin/env python3
"""Offline analysis of the paper recorder streams -> results/live/LIVE_NIGHT1.md (sections assembled by report()).
All numbers computed from DATA/<stream>/*.jsonl.gz.  Paper only."""
import os, sys, json, gzip, glob, io, math, collections
import numpy as np, pandas as pd, time
from cl import *

def jl(stream, contains=None):
    out = []
    for l in read_stream(stream):
        if contains and contains not in l: continue
        try: out.append(json.loads(l))
        except Exception: pass
    return out

def fee_ps(p, r): return r * p * (1 - p)

def q(a, qs=(0.1, 0.25, 0.5, 0.75, 0.9, 0.99)):
    a = np.asarray([x for x in a if x is not None and not (isinstance(x, float) and math.isnan(x))], float)
    if not len(a): return {}
    return {f"p{int(x*100)}": float(np.quantile(a, x)) for x in qs}

def md_table(df, floatfmt="{:.3f}"):
    if df is None or not len(df): return "(none)\n"
    cols = list(df.columns); s = "| " + " | ".join(map(str, cols)) + " |\n|" + "---|" * len(cols) + "\n"
    for r in df.itertuples(index=False):
        s += "| " + " | ".join(floatfmt.format(x) if isinstance(x, (float, np.floating)) else str(x) for x in r) + " |\n"
    return s

class World:
    def __init__(self):
        self.games = json.load(open(f"{DATA}/tonight.json"))
        self.tokens = json.load(open(f"{DATA}/tokens.json"))
        self.mk = {}; self.tok = {}
        for gi, g in enumerate(self.games):
            for m in g["markets"]:
                m = dict(m); m["game"] = g["slug"]; m["gi"] = gi; m["home"] = g["home"]; m["espn_id"] = g["espn_id"]
                self.mk[m["market_id"]] = m
                self.tok[m["yes_token"]] = (m["market_id"], 0); self.tok[m["no_token"]] = (m["market_id"], 1)
        self._tob = None; self._res = None

    # ---- top of book
    def tob(self):
        if self._tob is None:
            fs = sorted(glob.glob(f"{DATA}/tob/tob_*.jsonl.gz"))
            parts = [pd.read_csv(f, header=None, names=["t", "idx", "bid", "bsz", "ask", "asz"], compression="gzip", on_bad_lines="skip") for f in fs]
            d = pd.concat(parts, ignore_index=True) if parts else pd.DataFrame(columns=["t", "idx", "bid", "bsz", "ask", "asz"])
            d = d[pd.to_numeric(d.t, errors="coerce").notna()].copy()
            d["t"] = d.t.astype("int64"); d["idx"] = d.idx.astype(int)
            d = d.sort_values(["idx", "t"], kind="stable")
            self._tob = {int(i): g for i, g in d.groupby("idx")}
        return self._tob

    def tob_tok(self, tok):
        idx = self.tokens.index(tok) if not hasattr(self, "_ti") else self._ti[tok]
        return self.tob().get(idx)

    def _mk_ti(self):
        if not hasattr(self, "_ti"): self._ti = {t: i for i, t in enumerate(self.tokens)}

    def state_at(self, tok, t):
        """(bid,bsz,ask,asz) at time t (last update <= t) or None"""
        self._mk_ti(); g = self.tob().get(self._ti[tok])
        if g is None: return None
        i = np.searchsorted(g.t.values, t, side="right") - 1
        if i < 0: return None
        r = g.iloc[i]; return (r.bid, r.bsz, r.ask, r.asz)

    def mid_series(self, tok):
        self._mk_ti(); g = self.tob().get(self._ti[tok])
        if g is None: return np.array([]), np.array([])
        ok = g.bid.notna() & g.ask.notna() & ((g.ask - g.bid) <= 0.06)
        return g.t.values[ok.values], ((g.bid + g.ask) / 2).values[ok.values]

    # ---- outcomes
    def resolution(self):
        if self._res is None:
            self._res = {}
            try:
                r = json.load(open(f"{DATA}/resolution.json"))["markets"]
                for k, v in r.items():
                    if v["yes_final"] is not None: self._res[int(k)] = float(v["yes_final"])
            except Exception: pass
            # fallback: ESPN final/1H scores for what Gamma has not resolved
            plays = jl("espn")
            by = collections.defaultdict(list)
            for p in plays: by[p["game"]].append(p)
            for slug, ps in by.items():
                ps.sort(key=lambda x: x["ord"])
                last = ps[-1]
                if not any("End Game" in (p["type"] or "") or "End of Game" in (p["type"] or "") for p in ps): continue
                fin = (last["hs"], last["as_"])
                p2 = [p for p in ps if p["period"] <= 2]; h1 = (p2[-1]["hs"], p2[-1]["as_"]) if p2 else None
                for m in self.mk.values():
                    if m["game"] != slug or m["market_id"] in self._res: continue
                    t = m["market_type"]; home = m["home"]; hy = (m["yes_team"] == home) if m["yes_team"] else None
                    sc = h1 if t.startswith("1h") else fin
                    if sc is None: continue
                    mg = sc[0] - sc[1]; tot = sc[0] + sc[1]
                    if t.endswith("moneyline"): y = float(mg > 0) if hy else float(mg < 0)
                    elif t.endswith("spread"): y = float((mg + m["line"] > 0) if hy else (-mg + m["line"] > 0))
                    else: y = float(tot > m["line"])
                    self._res[m["market_id"]] = y
        return self._res

def restart_times():
    import re, calendar
    out = []
    for l in open(f"{DATA}/monitor.log"):
        if "recorder started" in l:
            hh = l[:8]; day = "2026-12-11"
            out.append(calendar.timegm(time.strptime(f"{day} {hh}", "%Y-%m-%d %H:%M:%S")) * 1000)
    return out

def first_set():
    """(game, recv) of the first poll of each game after every recorder (re)start - backlog of already-old plays"""
    rs = sorted(restart_times()); ev = jl("espn"); best = {}
    for p in ev:
        k = None
        for r in rs:
            if p["recv"] >= r: k = r
        if k is None: continue
        key = (p["game"], k)
        best[key] = min(best.get(key, 1 << 62), p["recv"])
    return {(g, r) for (g, _), r in best.items()}

def first_mask(df, gcol="game", rcol="recv"):
    fs = first_set()
    return pd.Series([(g, r) in fs for g, r in zip(df[gcol], df[rcol])], index=df.index)

def fix1():
    try: return int(open(f"{DATA}/FIX1_TS_MS").read())
    except Exception: return 0

# ------------------------------------------------------------------ A: coverage
def sec_coverage(W):
    s = "## 1. Coverage\n\n"
    st = json.load(open(f"{DATA}/recorder_status.json")) if os.path.exists(f"{DATA}/recorder_status.json") else {}
    ng = len(W.games); nm = len(W.mk)
    s += f"- Games: {ng}; markets recorded (moneyline, every spread rung, every total rung, 1H moneyline/spread/total): {nm}; tokens: {len(W.tokens)}\n"
    mt = collections.Counter(m["market_type"] for m in W.mk.values())
    s += "- Markets by type: " + ", ".join(f"{k}={v}" for k, v in sorted(mt.items())) + "\n"
    s += f"- Recorder counters at last status write: `{json.dumps(st.get('counts'))}`\n"
    # gaps in the CLOB stream
    ts = []
    for l in read_stream("clob"):
        try: ts.append(int(l.split("\t", 1)[0]))
        except Exception: pass
    ts = np.array(sorted(ts))
    if len(ts):
        gaps = np.diff(ts); big = np.where(gaps > 30000)[0]
        s += f"- CLOB WS: {len(ts):,} messages from {pd.to_datetime(ts[0], unit='ms')} to {pd.to_datetime(ts[-1], unit='ms')} UTC; gaps > 30 s: {len(big)}"
        if len(big): s += " (" + ", ".join(f"{pd.to_datetime(ts[i], unit='ms').strftime('%H:%M:%S')}+{gaps[i]/1000:.0f}s" for i in big[:10]) + ")"
        s += "\n"
    s += f"- Data on disk: {sum(os.path.getsize(f) for f in glob.glob(DATA + '/**/*', recursive=True) if os.path.isfile(f))/1e6:.0f} MB\n\n"
    return s

# ------------------------------------------------------------------ B: ESPN lag
def sec_espn(W):
    P = pd.DataFrame(jl("espn"))
    s = "## 2. ESPN feed lag\n\n"
    if P.empty: return s + "(no ESPN plays recorded)\n\n"
    P = P[(~P.backfill.fillna(False)) & (~first_mask(P))]
    pl = pd.DataFrame(jl("espn_poll"))
    s += "- The first poll of each game after the (re)start is excluded from lag statistics (it contains a backlog of already-old plays).\n"
    s += f"- ESPN plays recorded: {len(P):,} over {P.game.nunique()} games; summary polls: {len(pl):,} (every ~2.5 s per live game)\n"
    lg = P.lag_ms.dropna() / 1000
    s += "- Lag = our receive time minus the play's ESPN `wallclock` (wallclock has 1 s resolution in most plays). Quantiles (s): " + json.dumps({k: round(v, 2) for k, v in q(lg).items()}) + "\n"
    sc = P[P.scoring == True].lag_ms.dropna() / 1000
    s += "- Same for scoring plays only (s): " + json.dumps({k: round(v, 2) for k, v in q(sc).items()}) + f" (n={len(sc)})\n"
    if len(pl) and "age" in pl:
        s += f"- HTTP `Age` header present on {pl.age.notna().mean():.0%} of polls.\n"
    s += "\n"
    return s

# ------------------------------------------------------------------ C: book moves vs ESPN
def sec_book_vs_espn(W):
    P = pd.DataFrame(jl("espn"))
    s = "## 3. Did the book move before our ESPN feed reported the play?\n\n"
    if P.empty: return s + "(no data)\n\n"
    P = P[(~P.backfill.fillna(False)) & (~first_mask(P)) & (P.scoring == True) & P.wc.notna()]
    rows = []
    for g in W.games:
        gp = P[P.game == g["slug"]]
        if gp.empty: continue
        ml = next((m for m in g["markets"] if m["market_type"] == "moneyline"), None)
        if ml is None: continue
        tm_, mm = W.mid_series(ml["yes_token"])
        if len(tm_) < 10: continue
        for r in gp.itertuples():
            b0 = np.searchsorted(tm_, r.wc - 8000, side="right") - 1
            b1 = np.searchsorted(tm_, r.wc + 25000, side="right") - 1
            if b0 < 0 or b1 <= b0: continue
            base = mm[b0]; fin = mm[b1]; d = fin - base
            if abs(d) < 0.02: continue
            lo = np.searchsorted(tm_, r.wc - 8000, side="right"); hi = b1 + 1
            seg = mm[lo:hi]; ts = tm_[lo:hi]
            hit = np.where(np.abs(seg - base) >= 0.5 * abs(d))[0]
            if not len(hit): continue
            t_half = ts[hit[0]]
            rows.append(dict(game=g["slug"], play=r.text, wc=r.wc, recv=r.recv, delta=d, t_half_minus_wc=(t_half - r.wc) / 1000, t_half_minus_recv=(t_half - r.recv) / 1000))
    if not rows: return s + "(no scoring plays with a >= 2c moneyline move)\n\n"
    D = pd.DataFrame(rows)
    D.to_csv(f"{RES}/book_vs_espn_plays.csv", index=False)
    s += f"For {len(D)} scoring plays where the home-moneyline mid moved >= 2c within 25 s of the ESPN wallclock, time at which the mid first covers half of that move:\n\n"
    s += "- relative to ESPN wallclock (s): " + json.dumps({k: round(v, 2) for k, v in q(D.t_half_minus_wc).items()}) + "\n"
    s += "- relative to OUR ESPN receive time (s; negative = book moved BEFORE we saw the play): " + json.dumps({k: round(v, 2) for k, v in q(D.t_half_minus_recv).items()}) + "\n"
    s += f"- Share of plays where the book had already covered half the move before our feed received the play: {(D.t_half_minus_recv < 0).mean():.0%}\n\n"
    return s

# ------------------------------------------------------------------ D: signals
def load_trades(W):
    """all last_trade_price prints: columns ts(server ms), recv, tok, price, size, side"""
    rows = []
    import subprocess
    fl = sorted(glob.glob(f"{DATA}/clob/clob_*.jsonl.gz"))
    def _lines():
        for f in fl:
            p = subprocess.Popen(f"zcat '{f}' | grep -a last_trade_price", shell=True, stdout=subprocess.PIPE, text=True, errors="ignore")
            for l in p.stdout: yield l
            p.wait()
    for l in _lines():
        try:
            recv, raw = l.split("\t", 1); m = json.loads(raw)
        except Exception: continue
        for x in (m if isinstance(m, list) else [m]):
            if isinstance(x, dict) and x.get("event_type") == "last_trade_price":
                try: rows.append((int(x.get("timestamp", recv)), int(recv), x["asset_id"], float(x["price"]), float(x["size"]), x.get("side")))
                except Exception: pass
    return pd.DataFrame(rows, columns=["ts", "recv", "tok", "price", "size", "side"])

def backtest_model_fills(W, sigs, trades, d_s=15.0, ttl=20.0):
    """Mimic the backtest: signal time = ESPN wallclock + 15 s; first print in our direction with ts >= signal second + 1, within TTL,
    price <= limit; size = min($50/price, 50% of print size); each print used once; one fill per (market, side)."""
    # normalise prints into 'yes_price, tby'
    tr = trades.copy()
    info = tr.tok.map(W.tok)
    tr = tr[info.notna()].copy(); tr["mid"] = [i[0] for i in info[info.notna()]]; tr["is_no"] = [i[1] for i in info[info.notna()]]
    tby = np.where(tr.is_no == 0, tr.side == "BUY", tr.side == "SELL")
    tr["tby"] = tby; tr["yes_price"] = np.where(tr.is_no == 0, tr.price, 1 - tr.price)
    tr = tr.drop_duplicates(subset=["mid", "ts", "yes_price", "size", "tby"])
    tr = tr.sort_values("ts")
    by = {k: g for k, g in tr.groupby("mid")}
    used = set(); fills = {}
    for r in sigs.sort_values("play_wc").itertuples():
        if r.play_wc is None or (isinstance(r.play_wc, float) and math.isnan(r.play_wc)): continue
        key = (r.market_id, r.side)
        if key in fills: continue
        g = by.get(r.market_id)
        if g is None: continue
        t0 = (math.ceil(r.play_wc / 1000.0) + d_s + 1) * 1000
        sel = g[(g.ts >= t0) & (g.ts <= t0 + ttl * 1000) & (g.tby == (r.side == 0))]
        for pr in sel.itertuples():
            price = pr.yes_price if r.side == 0 else 1 - pr.yes_price
            if price <= r.limit + 1e-9 and pr.Index not in used:
                used.add(pr.Index)
                sh = min(CAP / price, 0.5 * pr.size)
                fills[key] = dict(price=price, sh=sh, cost=sh * price, fee=sh * fee_ps(price, r.fee_rate), sid=r.sid, ts=pr.ts, print_size=pr.size)
                break
    return fills

CAP = 50.0
def sec_signals(W):
    s = "## 4. Paper trader: lock-harvest signals\n\n"
    L = jl("signals")
    if not L: return s + "(no signals)\n\n"
    sig = pd.DataFrame([x for x in L if x["k"] == "sig"])
    sn = pd.DataFrame([x for x in L if x["k"] == "snap"])
    if sig.empty: return s + "(no signals)\n\n"
    res = W.resolution()
    fm = first_mask(sig, "game", "t"); nfp = int(fm.sum())
    sig = sig[~fm].copy()
    bad1h = sig.mtype.str.startswith("1h") & (sig.t < fix1()); n1h = int(bad1h.sum())
    sig = sig[~bad1h].copy()
    sig["yes_final"] = sig.market_id.map(res)
    sig["win"] = np.where(sig.side == 0, sig.yes_final, 1 - sig.yes_final)
    s += f"- {nfp} signals from each game's first poll after the restart were excluded (stale-backlog states).\n"
    s += f"- {n1h} one-half-market signals logged before 03:04 UTC were excluded: a bug in the live 1H-done flag (NaN halftime score) produced false 'exact' 1H signals until it was fixed and the recorder restarted at 03:04 UTC.\n"
    s += f"- Signals logged: {len(sig):,} ({sig.market_id.nunique()} distinct markets, {sig.game.nunique()} games); resolved: {sig.yes_final.notna().mean():.0%}\n"
    s += "- Signal = ESPN play whose model probability for a side is above the config's p_min (C1_LOCK_NONML p>=0.97, edge 1c, types total/spread/1H; C2 p>=0.95 edge 2c incl. moneyline; C3 exact-only p>=0.99 edge 0.5c).  Limit = p - edge (cap 0.99).  Repeat signals on the same market-side are throttled (>=20 s apart, max 8, stop after the first fill at +0).\n\n"
    cnt = sig.groupby(["cfg", "mtype"]).size().unstack(0).fillna(0).astype(int).reset_index()
    s += md_table(cnt)
    # flatten snapshots
    f = sn[sn.get("nobook").isna() if "nobook" in sn else slice(None)].copy() if len(sn) else sn
    fl = pd.json_normalize(f.fill) if len(f) and "fill" in f else pd.DataFrame()
    if len(fl): f = pd.concat([f.reset_index(drop=True), fl.add_prefix("f_")], axis=1)
    allsn = f
    OFFL = ["0", "250ms", "1s", "3s", "15s", "wc+16s"]
    out = []; per = {}
    for cfg in ("C1", "C2", "C3"):
        sg = sig[sig.cfg == cfg]
        for off in OFFL:
            sp = allsn[allsn.off == off]
            m = sg.merge(sp[["sid", "ask", "ask_sz", "f_sh", "f_cost", "f_fee", "f_avg", "f_depth_usd", "lag"]], on="sid", how="left")
            m["has_book"] = m.ask.notna()
            m["fillable"] = m.f_sh.fillna(0) > 0
            fills = m[m.fillable].sort_values("t").drop_duplicates(["market_id", "side"])
            fills = fills[fills.win.notna()]
            pnl = (fills.f_sh * fills.win - fills.f_cost - fills.f_fee)
            per[(cfg, off)] = fills.assign(pnl=pnl)
            out.append(dict(cfg=cfg, off=off, signals=len(m), with_ask=int(m.has_book.sum()), fillable=int(m.fillable.sum()), fills_dedup=len(fills),
                            usd=fills.f_cost.sum(), avg_px=(fills.f_cost.sum() / fills.f_sh.sum()) if fills.f_sh.sum() else np.nan,
                            win=fills.win.mean() if len(fills) else np.nan, pnl_usd=pnl.sum(), pnl_c_per_sh=100 * pnl.sum() / fills.f_sh.sum() if fills.f_sh.sum() else np.nan,
                            med_depth_usd=m.loc[m.fillable, "f_depth_usd"].median()))
    T = pd.DataFrame(out)
    s += "\n### Paper fills by execution delay after our ESPN receive time (cap $50/fill, real per-market fee, one fill per market-side, resolved only)\n\n" + md_table(T)
    T.to_csv(f"{RES}/signals_by_offset.csv", index=False)
    # backtest model
    tr = load_trades(W)
    s += f"\n- Prints captured (last_trade_price events): {len(tr):,}\n"
    bt = {}
    for cfg in ("C1", "C2", "C3"):
        sg = sig[sig.cfg == cfg]
        if len(tr): bt[cfg] = backtest_model_fills(W, sg, tr)
    rows = []
    for cfg, fills in bt.items():
        sg = sig[sig.cfg == cfg].drop_duplicates(["market_id", "side"]).set_index(["market_id", "side"])
        recs = []
        for key, fl_ in fills.items():
            r = sg.loc[key]; yf = res.get(key[0])
            if yf is None: continue
            win = yf if key[1] == 0 else 1 - yf
            recs.append(dict(price=fl_["price"], sh=fl_["sh"], cost=fl_["cost"], fee=fl_["fee"], win=win, pnl=fl_["sh"] * win - fl_["cost"] - fl_["fee"]))
        R = pd.DataFrame(recs)
        rows.append(dict(cfg=cfg, model="backtest-style (first print >= wallclock+16s)", fills=len(R), usd=R.cost.sum() if len(R) else 0, avg_px=(R.cost.sum() / R.sh.sum()) if len(R) else np.nan,
                         win=R.win.mean() if len(R) else np.nan, pnl_usd=R.pnl.sum() if len(R) else 0, pnl_c_per_sh=100 * R.pnl.sum() / R.sh.sum() if len(R) else np.nan))
    s += "\n### Backtest fill model applied to the same signals (prints from our own CLOB log)\n\n" + md_table(pd.DataFrame(rows))
    # paired comparison for C1
    if "C1" in bt and len(bt["C1"]):
        pr = []
        for key, fl_ in bt["C1"].items():
            row = dict(market_id=key[0], side=key[1], bt_px=fl_["price"], bt_sid=fl_["sid"])
            for off in ("0", "1s", "15s"):
                sp = allsn[(allsn.off == off) & (allsn.sid == fl_["sid"])]
                row["ask_" + off] = sp.ask.iloc[0] if len(sp) else np.nan
                row["fill_" + off] = (sp.f_sh.iloc[0] > 0) if len(sp) and not pd.isna(sp.f_sh.iloc[0]) else False
            pr.append(row)
        PR = pd.DataFrame(pr)
        s += f"\n### Paired: C1 signals the backtest model fills ({len(PR)}), price paid by backtest model vs ask visible to a millisecond trader\n\n"
        s += f"- backtest-model avg fill px {PR.bt_px.mean():.3f}; best ask at +0: {PR.ask_0.mean():.3f}, at +1s: {PR.ask_1s.mean():.3f}, at +15s: {PR.ask_15s.mean():.3f}\n"
        s += f"- share where an ask <= limit existed at +0 / +1s / +15s: {PR.fill_0.mean():.0%} / {PR.fill_1s.mean():.0%} / {PR.fill_15s.mean():.0%}\n"
        s += f"- ask(+0) - backtest px: " + json.dumps({k: round(v, 3) for k, v in q((PR.ask_0 - PR.bt_px)).items()}) + "\n"
        PR.to_csv(f"{RES}/paired_c1.csv", index=False)
    # signals with fills at +0 but none in backtest
    if "C1" in bt:
        c1 = per.get(("C1", "0"))
        if c1 is not None and len(c1):
            miss = c1[~c1.set_index(["market_id", "side"]).index.isin(list(bt["C1"].keys()))]
            s += f"\n- C1 signals fillable at +0 that the backtest model does NOT fill (no qualifying print within 20 s of wallclock+16 s): {len(miss)} of {len(c1)}; their paper P&L at +0: ${miss.pnl.sum():.2f} on ${miss.f_cost.sum():.2f}\n"
    sig.to_csv(f"{RES}/signals.csv", index=False)
    return s + "\n"

# ------------------------------------------------------------------ E: cross-market
def sec_xm(W):
    s = "## 5. Cross-market lag inside the same game (Polymarket data only)\n\n"
    L = jl("xm")
    J = pd.DataFrame([x for x in L if x["k"] == "jump"]); N = [x for x in L if x["k"] == "snap"]
    if J.empty: return s + "(no main-market jumps >= 3c/1 s were detected)\n\n"
    res = W.resolution()
    s += (f"- Jump definition: moneyline YES mid, or the spread rung closest to 50%, moves >= 3c within 1 s (families: full-game margin ladder [moneyline + spreads], full-game totals, 1H margin, 1H totals; 4 s hold-off per family). "
          f"Detected {len(J)} jumps in {J.game.nunique()} games.\n")
    s += "- Implied value of an alt rung after a jump: ladder fitted pre-jump by probit regression (mean mu, sigma), driver rung's new mid fixes mu', rung implied = its own pre-jump mid + [Phi((mu'-thr)/sigma) - Phi((mu-thr)/sigma)] (keeps each rung's idiosyncratic price).  This is an approximation (normal margin/total distribution).\n"
    s += "\n" + md_table(J.groupby(["fam", "drv_type"]).agg(jumps=("jid", "size"), med_abs_move=("new", lambda x: float(np.median(np.abs(x - J.loc[x.index, "old"])))), med_sigma=("sigma", "median"), med_fit_rms=("rms", "median")).reset_index())
    # repricing latency per rung from tob
    lat = []
    for j in J.itertuples():
        for mid, pre, v in j.rungs:
            if pre is None or abs(v - pre) < 0.015: continue
            m = W.mk[mid]; tm_, mm = W.mid_series(m["yes_token"])
            if not len(tm_): continue
            i0 = np.searchsorted(tm_, j.t - 1000, side="right")
            seg = mm[i0:]; ts = tm_[i0:]
            # progress toward v relative to pre
            prog = (seg - pre) / (v - pre)
            hit = np.where((prog >= 0.5) & (ts >= j.t - 1000))[0]
            l = (ts[hit[0]] - j.t) if len(hit) else np.nan
            lat.append(dict(jid=j.jid, fam=j.fam, game=j.game, market_id=mid, mtype=m["market_type"], line=m["line"], delta=v - pre, lat_ms=l))
    LA = pd.DataFrame(lat)
    if len(LA):
        LA.to_csv(f"{RES}/xm_rung_latency.csv", index=False)
        s += f"\n### Time until each other rung reprices (>= 50% of the implied move; rungs whose implied move >= 1.5c; n={len(LA)})\n\n"
        ok = LA.lat_ms.dropna()
        s += "- latency from the jump-detection time (ms; negative = rung moved before the driver crossed our threshold): " + json.dumps({k: round(v) for k, v in q(ok).items()}) + "\n"
        s += f"- never repriced (>=50%) in the recorded tail: {LA.lat_ms.isna().mean():.0%}; within 100 ms {(LA.lat_ms<=100).mean():.0%}; within 500 ms {(LA.lat_ms<=500).mean():.0%}; within 1 s {(LA.lat_ms<=1000).mean():.0%}; within 3 s {(LA.lat_ms<=3000).mean():.0%}; within 10 s {(LA.lat_ms<=10000).mean():.0%}\n\n"
        g = LA.groupby("fam").lat_ms.describe(percentiles=[.5, .9]).reset_index()
        s += md_table(g)
    # stale asks at offsets
    rows = []; fills = []
    for x in N:
        for b in x["buys"]:
            mid, side, ask, asz, v, sh, cost, fee, dep = b
            fills.append(dict(jid=x["jid"], off=x["off"], market_id=mid, side=side, ask=ask, v=v, sh=sh, cost=cost, fee=fee, depth_usd=dep))
    F = pd.DataFrame(fills)
    NN = pd.DataFrame([{k: x[k] for k in ("jid", "off", "n")} for x in N])
    s += "\n### Stale asks remaining after a jump (ask + fee <= implied value; depth = all ask levels with ask+fee <= implied - 1c)\n\n"
    tab = []
    for off in (100, 500, 1000, 3000, 10000):
        f = F[F.off == off] if len(F) else F
        nj = NN[NN.off == off].jid.nunique()
        if len(f):
            net = f[f.sh > 0]
            per_j = net.groupby("jid").depth_usd.sum().reindex(NN[NN.off == off].jid.unique()).fillna(0)
            tab.append(dict(offset_ms=off, jumps=nj, rung_sides_ask_below_implied=len(f), rung_sides_ge_1c_edge=len(net), jumps_with_any=int((per_j > 0).sum()),
                            median_depth_usd_per_jump=per_j.median(), mean_depth_usd_per_jump=per_j.mean(), p90_depth_usd_per_jump=per_j.quantile(.9),
                            avg_edge_c=100 * (net.v - net.ask).mean() if len(net) else np.nan))
        else: tab.append(dict(offset_ms=off, jumps=nj))
    s += md_table(pd.DataFrame(tab))
    # paper P&L
    if len(F):
        F["yes_final"] = F.market_id.map(res); F["win"] = np.where(F.side == 0, F.yes_final, 1 - F.yes_final)
        F = F[F.sh > 0]
        s += "\n### Paper trade: after a jump, buy alt rungs with ask + fee <= implied - 1c (walk the book, $50 cap per rung-side per jump); P&L at resolution\n\n"
        out = []
        for var, FF in (("all", F), ("midrange", F[(F.v.between(0.15, 0.85)) & (F.ask >= 0.10)])):
            for off in (100, 500, 1000, 3000, 10000):
                f = FF[(FF.off == off) & FF.win.notna()]
                fa = f.copy(); fd = f.sort_values("jid").drop_duplicates(["market_id", "side"])
                for nm, d in (("all fills", fa), ("first fill per market-side", fd)):
                    pnl = d.sh * d.win - d.cost - d.fee
                    out.append(dict(rungs=var, offset_ms=off, which=nm, fills=len(d), usd=d.cost.sum(), avg_px=d.cost.sum() / d.sh.sum() if d.sh.sum() else np.nan, avg_implied_v=(d.v * d.sh).sum() / d.sh.sum() if d.sh.sum() else np.nan,
                                    win=(d.win * d.sh).sum() / d.sh.sum() if d.sh.sum() else np.nan, pnl_usd=pnl.sum(), pnl_c_per_sh=100 * pnl.sum() / d.sh.sum() if d.sh.sum() else np.nan))
        s += "(`midrange` = only rungs whose implied value is 0.15-0.85 and ask >= 10c, i.e. excluding the far tails where the normal approximation is poor.)\n\n"
        s += md_table(pd.DataFrame(out))
        # really stale vs correctly priced: did the same token's ask rise to the implied level within 10 s?
        jt = J.set_index("jid").t
        W._mk_ti()
        st = []
        for r in F[F.off == 1000].itertuples():
            m = W.mk[r.market_id]; tok = m["yes_token"] if r.side == 0 else m["no_token"]
            a10 = W.state_at(tok, jt[r.jid] + 10000)
            a0 = W.state_at(tok, jt[r.jid] - 1000)
            if a10 is None or a10[2] is None or pd.isna(a10[2]): cls = "no ask at +10s"
            elif a10[2] >= r.v - 0.01: cls = "repriced (ask reached implied-1c within 10 s)"
            else: cls = "stayed cheap (ask < implied-1c at +10 s)"
            st.append(dict(cls=cls, win=r.win, v=r.v, ask=r.ask))
        ST = pd.DataFrame(st)
        if len(ST):
            g = ST.groupby("cls").agg(n=("win", "size"), n_resolved=("win", lambda x: x.notna().sum()), win_rate=("win", "mean"), mean_implied=("v", "mean"), mean_ask=("ask", "mean")).reset_index()
            s += "\n### Really stale or correctly priced? (fills at +1 s, classified by whether the market later moved up to our implied value)\n\n" + md_table(g)
    return s + "\n"

# ------------------------------------------------------------------ F: sports feed
def sec_sports(W):
    s = "## 6. Polymarket sports score feed (wss://sports-api.polymarket.com/ws)\n\n"
    rows = []
    for l in read_stream("sports"):
        try:
            recv, raw = l.split("\t", 1); x = json.loads(raw); x["_recv"] = int(recv); rows.append(x)
        except Exception: pass
    if not rows: return s + "(no NBA messages captured)\n\n"
    D = pd.DataFrame(rows).rename(columns={"_recv": "recv_"}).sort_values("recv_")
    s += "- Endpoint `wss://sports-api.polymarket.com/ws` needs no subscription message; it pushes JSON for all sports (NBA rows have `leagueAbbreviation=nba`, `gameId` = the Gamma event gameId, `homeTeam`, `awayTeam`, `status`, `score` \"a-b\", `period` (Q1..Q4/End Qn/HT/FT), `elapsed` (clock mm:ss, often empty), `live`, `ended`).\n"
    s += f"- NBA messages captured: {len(D):,} for {D.gameId.nunique()} games.  Sample:\n```\n" + "\n".join(json.dumps({k: v for k, v in r.items() if not (isinstance(v, float) and math.isnan(v))})[:260] for r in rows[:2]) + "\n```\n"
    # score-change timeline per game vs ESPN
    P = pd.DataFrame(jl("espn"))
    if P.empty: return s + "\n"
    P = P[(~first_mask(P)) & (P.scoring == True)]
    gid = {str(g["poly_game_id"]): g for g in W.games}
    res = []
    for g_, d in D.groupby("gameId"):
        g = gid.get(str(int(g_))) if not pd.isna(g_) else None
        if g is None: continue
        d = d.drop_duplicates("score")
        sc = {}
        for r in d.itertuples():
            try: a, b = [int(x) for x in str(r.score).split("-")]
            except Exception: continue
            sc.setdefault(a + b, r.recv_)
        e = P[P.game == g["slug"]].sort_values("ord")
        e = e.drop_duplicates(e.hs.add(e.as_).name if False else "ord")
        tot = (e.hs + e.as_)
        e = e.assign(tot=tot).drop_duplicates("tot", keep="first")
        for r in e.itertuples():
            ts = sc.get(int(r.tot))
            if ts is not None: res.append(dict(game=g["slug"], tot=int(r.tot), espn_recv=r.recv, espn_wc=r.wc, sports_recv=ts, sports_minus_espn_recv_s=(ts - r.recv) / 1000, sports_minus_wc_s=None if pd.isna(r.wc) else (ts - r.wc) / 1000))
    R_ = pd.DataFrame(res)
    if len(R_):
        R_.to_csv(f"{RES}/sports_vs_espn.csv", index=False)
        s += f"\n### Score-change timing: first Polymarket sports-feed message showing a new total vs. our ESPN receive of the play that produced it (n={len(R_)} score changes)\n\n"
        s += "- sports_recv - espn_recv (s; positive = Polymarket's feed is LATER than ESPN summary polling): " + json.dumps({k: round(v, 2) for k, v in q(R_.sports_minus_espn_recv_s).items()}) + "\n"
        s += "- sports_recv - ESPN wallclock (s): " + json.dumps({k: round(v, 2) for k, v in q(R_.sports_minus_wc_s.dropna()).items()}) + "\n"
        s += f"- share of score changes where the sports feed arrived before our ESPN poll: {(R_.sports_minus_espn_recv_s < 0).mean():.0%}\n"
        bp = f"{RES}/book_vs_espn_plays.csv"
        if os.path.exists(bp):
            B = pd.read_csv(bp)
            B = B.merge(R_.rename(columns={"espn_recv": "recv"})[["game", "recv", "sports_recv"]], on=["game", "recv"], how="inner")
            if len(B):
                B["t_half_minus_sports"] = (B.recv + B.t_half_minus_recv * 1000 - B.sports_recv) / 1000
                s += f"- vs book moves (n={len(B)} plays with >=2c moneyline move): book covered half the move relative to the sports-feed arrival (s; negative = book moved before the sports feed): " + json.dumps({k: round(v, 2) for k, v in q(B.t_half_minus_sports).items()}) + "\n"
    return s + "\n"

def sec_handcheck(W):
    s = "## 4b. Hand-check of C3 (exact-state) signals end to end\n\n"
    res = W.resolution(); fx = fix1()
    L = jl("signals"); sig = pd.DataFrame([x for x in L if x["k"] == "sig"]); sn = pd.DataFrame([x for x in L if x["k"] == "snap" and x["off"] == "0"])
    if sig.empty: return s + "(none)\n\n"
    m = sig.merge(sn[["sid", "ask", "ask_sz"]], on="sid")
    a = m[(m.cfg == "C3") & (m.t >= fx) & m.market_id.isin(res.keys()) & m.ask.notna()].drop_duplicates("market_id")
    a = pd.concat([a[a.mtype == "total"].head(1), a[a.mtype == "spread"].head(1), a[a.mtype.str.startswith("1h")].head(1), a.head(3)]).drop_duplicates("sid").head(3)
    for r in a.itertuples():
        mk = W.mk[r.market_id]; tok = mk["yes_token"] if r.side == 0 else mk["no_token"]
        s += (f"- `{r.sid}` {r.game}: **{mk['question']}** (YES token = '{mk['yes_outcome']}', NO token = '{mk['no_outcome']}').  Play: \"{r.play_text}\", period {r.period}, clock {r.clock:.0f}s, score home {r.hs:.0f} - away {r.as_:.0f}.  "
              f"Model P(side) = {r.p:.3f} (exact={r.exact}), side = {'YES' if r.side == 0 else 'NO'} token (id matches market: {r.tok == tok}), best ask at +0 = {r.ask} (size {r.ask_sz}), limit {r.limit}.  Gamma yes_final = {res[r.market_id]} -> side wins = {res[r.market_id] if r.side == 0 else 1 - res[r.market_id]}.\n")
    b = m[(m.cfg == "C3") & (m.t < fx) & m.mtype.str.startswith("1h") & m.market_id.isin(res.keys()) & (m.ask < 0.05)].head(1)
    for r in b.itertuples():
        mk = W.mk[r.market_id]
        s += (f"- **Bug example (pre-fix, excluded from results)**: {r.game} {mk['question']}; play period {r.period} clock {r.clock:.0f}s score {r.hs:.0f}-{r.as_:.0f}; the model said P(side)={r.p} (exact) but the book asked {r.ask} and Gamma resolved yes_final={res[r.market_id]}.  "
              "Cause: the live frame left the halftime score NaN until a period-3 play existed, so every 'exact 1H' comparison evaluated False and flipped the signal to the opposite token.  Token/outcome orientation (YES=outcome[0]) was verified correct in the examples above.\n")
    return s + "\n"

def report():
    W = World()
    parts = ["# LIVE_NIGHT1 - paper-only live recorder, NBA night of 2026-12-10/11 (UTC)\n\nPaper only: no orders were placed, no wallet/keys used.  Public read-only endpoints: Gamma, CLOB market websocket, Polymarket sports websocket, ESPN summary.\n\n"]
    for f in (sec_coverage, sec_espn, sec_book_vs_espn, sec_signals, sec_handcheck, sec_xm, sec_sports):
        try: parts.append(f(W))
        except Exception as e:
            import traceback; parts.append(f"## {f.__name__}\n\nFAILED: {e}\n```\n{traceback.format_exc()[-800:]}\n```\n\n")
    open(f"{RES}/LIVE_NIGHT1_auto.md", "w").write("".join(parts))
    print("".join(parts))

if __name__ == "__main__":
    report()
