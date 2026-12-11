"""Decisions (state + hypotheses -> model p), signal generation per config, and fill simulation.  Paper only."""
import numpy as np, pandas as pd, data, nowstate as N, infer, feats
CLASSES = [(0, 0), (1, 0), (2, 0), (3, 0), (0, 1), (0, 2), (0, 3)]
TYPES = {"total", "spread", "1h_moneyline", "1h_spread", "1h_total"}
PMIN, EDGE, CAP = 0.97, 0.01, 50.0
HIST_CONF = 0.30
CFGS = {}
for d in (0.3, 1.0):
    for name, mode, th in (("pt30", "point", 0.30), ("pt45", "point", 0.45), ("rb35", "robust", 0.35), ("rb50", "robust", 0.50)):
        CFGS[f"d{d}_{name}"] = dict(delay=d, mode=mode, th=th)

def true_score(F, t):
    S = F.S; j = np.searchsorted(S.wallclock_ms.values, t, side="right") - 1
    return (None, None) if j < 0 else (int(S.home_score.values[j]), int(S.away_score.values[j]))

def build_decisions(slug, C, post, delay, F=None):
    """C: candidate rows of this game (sorted by c), post: n x 7 posterior matrix. Returns list of dicts incl. panel p arrays."""
    F = F or N.Feed(slug); g = F.g
    C = C.reset_index(drop=True); hist = []; rows = []; meta = []
    for i, r in C.iterrows():
        T = int(r.c + delay * 1000)
        obs = F.obs_at(T); xrow = F.espn_row_at(T)
        if obs is None or xrow is None: meta.append(None); continue
        for dh, da in CLASSES: rows.append(N.make_row(F, T, obs, xrow, hist, dh, da))
        ts_h, ts_a = true_score(F, T - N.L_BOOK)
        meta.append(dict(i=i, T=T, c=int(r.c), obs_src=int(obs.src), obs_H=int(obs.H), obs_A=int(obs.A), obs_e0=int(obs.e0), true_H=ts_h, true_A=ts_a,
                         est_H=rows[-7]["home_score"], est_A=rows[-7]["away_score"], per=rows[-7]["period"], tleft=rows[-7]["t"], n_hist=len(hist)))
        k = int(np.argmax(post[i, 1:])) + 1
        if post[i, k] >= HIST_CONF:
            dh, da = CLASSES[k]; hist.append((int(r.c), dh, da))
    if not rows: return []
    R_, P = N.panel_for(F, rows)
    mids = [m["market_id"] for m in g["markets"]]; mi = {m: j for j, m in enumerate(mids)}
    A = np.full((len(rows), len(mids)), np.nan)
    A[P.si.values, [mi[x] for x in P.market_id.values]] = P.p.values
    out = []; q = 0
    for m in meta:
        if m is None: continue
        m["p"] = A[q * 7:(q + 1) * 7]; q += 1; out.append(m)
    return out, mids

def gen_signals(slug, decs, mids, post, cfg, kind="inf", dec_t_shift=None):
    g = data.GBY[slug]; mk = {m["market_id"]: m for m in g["markets"]}; rows = []
    for d in decs:
        i = d["i"]; ps = post[i]
        if cfg["mode"] == "point":
            k = int(np.argmax(ps[1:])) + 1
            if ps[k] < cfg["th"]: continue
            hyp = [k]
        else:
            if 1 - ps[0] < cfg["th"]: continue
            hyp = [0] + [k for k in range(1, 7) if ps[k] >= 0.10]
        Pm = d["p"][hyp]                                    # hyps x markets
        pyes = np.nanmin(Pm, 0); pno = 1 - np.nanmax(Pm, 0)
        for j, mid in enumerate(mids):
            m = mk[mid]
            if m["market_type"] not in TYPES: continue
            for side, pside in ((0, pyes[j]), (1, pno[j])):
                if not np.isfinite(pside) or pside < PMIN - 1e-12: continue
                lim = min(pside - EDGE, 0.99); tick = m.get("tick", 0.01) or 0.01
                lim = np.floor(lim / tick + 1e-9) * tick
                rows.append(dict(game=slug, kind=kind, T=d["T"], c=d["c"], market_id=mid, mtype=m["market_type"], side=side, p=float(pside), limit=float(lim),
                                 tok=(m["yes_token"] if side == 0 else m["no_token"]), rate=m["fee_rate"], tick=tick, hyp=int(hyp[0]) if len(hyp) == 1 else -1,
                                 est_H=d["est_H"], est_A=d["est_A"], true_H=d["true_H"], true_A=d["true_A"], obs_src=d["obs_src"], obs_H=d["obs_H"], obs_A=d["obs_A"],
                                 per=d["per"], tleft=d["tleft"], q=m["question"]))
    return pd.DataFrame(rows)

# ------------------------------------------------------------------ fills
TOB = None
def tob():
    global TOB
    if TOB is None: TOB = data.load_tob()
    return TOB

def top_at(tok, t):
    a = tob().get(data.TI[tok])
    if a is None: return None
    i = np.searchsorted(a["t"], t, side="right") - 1
    if i < 0: return None
    return float(a["ask"][i]), float(a["asz"][i])

def simulate_top(sig, off_ms, ladders=None):
    """fills at T + off. ladders: optional dict (tok, t_ms)->list[(price,size)] ascending (full depth); else top level only."""
    fills = []; used = {}
    for r in sig.sort_values(["T", "market_id", "side"]).itertuples():
        t = r.T + off_ms
        if ladders is not None:
            lv = ladders.get((r.tok, t))
            if lv is None: continue
        else:
            ta = top_at(r.tok, t)
            if ta is None or not np.isfinite(ta[0]): continue
            lv = [ta]
        key = (r.market_id, r.side); room = CAP - used.get(key, 0.0)
        sh = 0.0; cost = 0.0; fee = 0.0
        for px, sz in lv:
            if px > r.limit + 1e-9 or room - cost < 0.01: break
            take = min(sz, (room - cost) / px); sh += take; cost += take * px; fee += take * r.rate * px * (1 - px)
        if sh < 5 - 1e-9: continue
        sh = np.floor(sh * 100) / 100
        if sh < 5: continue
        cost_ = sum(0 for _ in [])  # recompute exact cost for floored shares (walk again)
        sh_left = sh; cost = 0.0; fee = 0.0
        for px, sz in lv:
            if px > r.limit + 1e-9 or sh_left <= 1e-9: break
            take = min(sz, sh_left); sh_left -= take; cost += take * px; fee += take * r.rate * px * (1 - px)
        used[key] = used.get(key, 0.0) + cost
        yf = data.RESOL.get(int(r.market_id))
        win = np.nan if yf is None else (yf if r.side == 0 else 1 - yf)
        fills.append(dict(game=r.game, kind=r.kind, T=r.T, t_fill=t, c=r.c, market_id=r.market_id, mtype=r.mtype, side=r.side, p=r.p, limit=r.limit, shares=sh, cost=cost, fee=fee,
                          avg=cost / sh, win=win, pnl=(sh * win - cost - fee), est_H=r.est_H, est_A=r.est_A, true_H=r.true_H, true_A=r.true_A, obs_src=r.obs_src, obs_H=r.obs_H,
                          obs_A=r.obs_A, per=r.per, tleft=r.tleft, q=r.q, tok=r.tok))
    return pd.DataFrame(fills)

def summarize(F):
    if F is None or not len(F): return dict(fills=0, usd=0.0, avg_px=np.nan, win=np.nan, pnl=0.0, cps=np.nan)
    sh = F.shares.sum()
    return dict(fills=len(F), usd=F.cost.sum(), avg_px=F.cost.sum() / sh, win=F.win.mean(), pnl=F.pnl.sum(), cps=100 * F.pnl.sum() / sh)
