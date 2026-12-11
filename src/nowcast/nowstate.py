"""Feed observations, state estimation (feed + inferred events) and model probabilities (game-state models)."""
import re, numpy as np, pandas as pd, data, espnS
import states as ST, tm as TM
LAG_S = 22000      # sports-WS receive minus real event time (ms)
L_BOOK = 2500      # book reaction minus real event time (ms)
RHO = 0.25; CLK_FLOOR = 1.0
H1DONE = {"End Q2", "HT", "Q3", "End Q3", "Q4", "End Q4", "OT", "End OT", "FT", "VFT"}
_M = None
def models():
    global _M
    if _M is None: _M = TM.load()
    return _M

def clock_s(x):
    try: m, s = x.split(":"); return int(m) * 60 + float(s)
    except Exception: return None

def per_clk(period, el):
    """sports-WS period string / elapsed -> (period int, clock left in period s, h1done)"""
    if period in ("Q1", "Q2", "Q3", "Q4"):
        c = clock_s(el) if el else (720.0 if period in ("Q3", "Q4", "Q1") else None)
        return int(period[1]), c, period in ("Q3", "Q4")
    if period == "OT": return 5, (clock_s(el) if el else 300.0), True
    if period == "HT": return 2, 0.0, True
    m = re.match(r"End Q(\d)", period or "")
    if m: n = int(m.group(1)); return n, 0.0, n >= 2
    if period in ("End OT",): return 5, 0.0, True
    return 4, 0.0, True

class Feed:
    def __init__(self, slug):
        self.slug = slug; self.g = data.GBY[slug]; self.S = espnS.get_S(slug)
        self.Sord = {int(o): i for i, o in enumerate(self.S.ord.values)}
        E = _espn(); e = E[E.game == slug].sort_values("recv").reset_index(drop=True)
        self.e = e
        rs = data.restart_ms()
        # sports
        Sp = _sports(); d = Sp[Sp.game == slug].sort_values("recv")
        d = d[~d.recv.apply(lambda t: any(r <= t < r + 20000 for r in rs))]
        sc = d.score.str.split("-", expand=True).astype(int)
        pairs = set(zip(e.hs.astype(int), e.as_.astype(int)))
        o1 = sum((a, b) in pairs for a, b in zip(sc[0], sc[1])); o2 = sum((b, a) in pairs for a, b in zip(sc[0], sc[1]))
        h, a = (sc[0], sc[1]) if o1 >= o2 else (sc[1], sc[0])
        rows = []
        for r, hh, aa in zip(d.itertuples(), h, a):
            p, c, h1 = per_clk(r.period, r.elapsed)
            if c is None: continue
            rows.append((r.recv, r.recv - LAG_S, p, c, int(hh), int(aa), 1, h1, -1))
        for r in e.itertuples():
            if np.isnan(r.hs) or r.period is None: continue
            rows.append((r.recv, r.wc, int(r.period), float(r.clock), int(r.hs), int(r.as_), 0, r.period >= 3, int(r.ord)))
        O = pd.DataFrame(rows, columns=["recv", "e0", "per", "clk", "H", "A", "src", "h1", "ord"]).sort_values("recv", kind="stable").reset_index(drop=True)
        self.O = O; self.recv = O.recv.values
        e0 = O.e0.values; best = np.zeros(len(O), int); b = 0
        for i in range(len(O)):
            if e0[i] >= e0[b]: b = i
            best[i] = b
        self.best = best
        self.erecv = e.recv.values
    def obs_at(self, T):
        k = np.searchsorted(self.recv, T, side="right") - 1
        return None if k < 0 else self.O.iloc[self.best[k]]
    def espn_row_at(self, T):
        k = np.searchsorted(self.erecv, T, side="right") - 1
        if k < 0: return None
        # latest by ord among received
        sub = self.e.iloc[:k + 1]; o = int(sub.ord.max())
        i = self.Sord.get(o)
        if i is None:
            cand = [x for x in self.Sord if x <= o]
            if not cand: return None
            i = self.Sord[max(cand)]
        return self.S.iloc[i]

_E = None; _SP = None
def _espn():
    global _E
    if _E is None:
        E = pd.DataFrame(data.read_jl("espn")); _E = E.sort_values(["game", "ord", "recv"]).drop_duplicates(["game", "ord"], keep="first")
    return _E
def _sports():
    global _SP
    if _SP is None:
        S = pd.DataFrame(data.read_jl("sports")); S["game"] = S.gameId.map({g["poly_game_id"]: g["slug"] for g in data.GAMES}); _SP = S
    return _SP

def sec_left(per, clk):
    if per <= 4: return (4 - per) * 720 + clk, per
    return clk, per

def make_row(F, T, obs, xrow, inferred, dh=0, da=0, extrap=True):
    """state row at time T from feed obs + inferred events [(c, dpts_home, dpts_away)] + hypothesis (dh,da)"""
    g = F.g
    clk = obs.clk
    if extrap and not (clk == 0.0):
        clk = max(CLK_FLOOR, obs.clk - RHO * max(0.0, (T - obs.e0) / 1000.0))
    ih = sum(x[1] for x in inferred if x[0] - L_BOOK > obs.e0); ia = sum(x[2] for x in inferred if x[0] - L_BOOK > obs.e0)
    H = obs.H + ih + dh; A = obs.A + ia + da
    per = int(obs.per); t_left, _ = sec_left(per, clk)
    el = 2880 - t_left if per <= 4 else 2880 + (per - 5) * 300 + (300 - t_left)
    h1d = bool(obs.h1) or bool(xrow is not None and xrow.h1_done)
    S = F.S; h2 = S[S.period == 2]
    h1m = float(h2.margin.iloc[-1]) if len(h2) else np.nan; h1t = float(h2.cur_total.iloc[-1]) if len(h2) else np.nan
    pts_inf = ih + ia + dh + da
    return dict(espn_id=str(g["espn_id"]), period=per, t=float(t_left), game_sec_elapsed=float(el), home_score=H, away_score=A, margin=H - A, cur_total=H + A,
                poss_home=0, poss_pending=False, ft_owed=0, home_pf=(xrow.home_pf if xrow is not None else 0), away_pf=(xrow.away_pf if xrow is not None else 0),
                p0=g["p0"], pre_total=g["pre_total"], rec_pts=((xrow.rec_pts if xrow is not None else 0) + pts_inf), rec_secs=(xrow.rec_secs if xrow is not None else 360.0),
                is_last=False, h1_done=h1d, h1_margin=(h1m if h1d else np.nan), h1_total=(h1t if h1d else np.nan), trig_t=int(T))

def markets_df(g):
    return pd.DataFrame([dict(market_id=m["market_id"], market_type=m["market_type"], line=m["line"], yes_team=m["yes_team"], home=g["home"], espn_event_id=str(g["espn_id"])) for m in g["markets"]])

def panel_for(F, rows):
    """rows: list of state dicts -> DataFrame P (market_id, si, p, exact, typ)"""
    R_ = pd.DataFrame(rows)
    P = ST.build_panel(markets_df(F.g), R_)
    return R_, P
