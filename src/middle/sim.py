"""Middle-strategy simulator on real Polymarket prints (see results/middle/SPEC.md).  All fills = real prints strictly after decision time."""
import numpy as np, pandas as pd

FEE_MIN = 0.03; BAND = (0.05, 0.95); TTL = 10; CAP = 50.0; MINSH = 5.0; WIN = 3.5 * 3600; TOL = 0.01
MAXPK = 6; COOL_B = 300; COOL_A = 120
USED = set()   # (market, side, print index, kind) already consumed by an earlier package of this game (one print fills one order)


class Rung:
    __slots__ = ("mid", "lad", "ml", "c", "upyes", "up_side", "fr", "yf", "ts", "q", "side", "yp", "sz", "t", "p", "z")

    def __init__(self, row, ts, yp, sz, tby):
        self.mid = int(row.market_id); self.yf = float(row.yes_final)
        self.fr = max(float(row.fee_rate) if row.fee_rate == row.fee_rate else 0.0, FEE_MIN)
        mt = row.market_type
        self.ml = mt == "moneyline"
        if mt == "total":
            self.lad = "T"; self.c = float(row.line); self.upyes = True
        elif mt == "spread":
            self.lad = "M"
            if row.yes_team == row.home: self.c = -float(row.line); self.upyes = True
            else: self.c = float(row.line); self.upyes = False
        else:
            self.lad = "M"; self.c = 0.0; self.upyes = bool(row.yes_team == row.home)
        self.up_side = 1 if self.upyes else 0
        o = np.argsort(ts, kind="stable")
        self.ts = ts[o].astype(np.int64); yp = yp[o].astype(np.float64); self.sz = sz[o].astype(np.float64); tby = tby[o]
        self.side = tby.astype(np.int8); self.yp = yp
        self.q = yp if self.upyes else 1.0 - yp
        tp = np.where(tby, yp, 1.0 - yp)
        self.t = {}; self.p = {}; self.z = {}
        for s in (0, 1):
            m = self.side == s
            self.t[s] = self.ts[m]; self.p[s] = tp[m]; self.z[s] = self.sz[m]


class Game:
    def __init__(self, gid, date, gs):
        self.id = gid; self.date = date; self.gs = int(gs); self.lads = {"T": [], "M": []}; self.end = 0

    def add(self, r):
        self.lads[r.lad].append(r); self.end = max(self.end, int(r.ts[-1]) + 600)


def build(mk, f, excl=False):
    if excl:
        f = f[(f.yes_price > 0.02) & (f.yes_price < 0.98)]
    f = f.sort_values(["market_id", "ts"], kind="stable")
    mid = f.market_id.values; ts = f.ts.values; yp = f.yes_price.values; sz = f["size"].values; tby = f.tby.values
    games = {}
    ids = mk.market_id.values
    lo = np.searchsorted(mid, ids, "left"); hi = np.searchsorted(mid, ids, "right")
    for k, row in enumerate(mk.itertuples(index=False)):
        if hi[k] - lo[k] < 1: continue
        if row.market_type == "spread" and row.yes_team not in (row.home, row.away): continue
        r = Rung(row, ts[lo[k]:hi[k]], yp[lo[k]:hi[k]], sz[lo[k]:hi[k]], tby[lo[k]:hi[k]])
        g = games.get(row.event_id)
        if g is None:
            g = games[row.event_id] = Game(int(row.event_id), str(row.game_date), row.game_start_ts)
        g.add(r)
    return [g for g in games.values() if any(r.ml for r in g.lads["M"])]


# ---------------------------------------------------------------- fills
def fee(p, fr): return fr * p * (1.0 - p)


def buy_fill(R, side, t_dec, limit, slip, max_sh=None, shift=0):
    ts = R.t[side]; px = R.p[side]; z = R.z[side]; lo = t_dec - shift
    i0 = np.searchsorted(ts, lo, "right"); i1 = np.searchsorted(ts, lo + TTL, "right")
    for i in range(i0, i1):
        p = px[i]
        if p <= limit + 1e-12 and BAND[0] <= p <= BAND[1] and (R.mid, side, i, "B") not in USED:
            pe = min(p + slip, 0.999); sh = min(CAP / pe, 0.5 * z[i])
            if max_sh is not None: sh = min(sh, max_sh)
            if sh >= MINSH - 1e-9:
                return dict(k="B", R=R, side=side, ts=int(ts[i]) + shift, px=pe, sh=sh, psz=float(z[i]), fr=R.fr, key=(R.mid, side, int(i), "B"))
    return None


def sell_fill(R, side, t_dec, limit, held, slip, t_max=None, maxp=200):
    os_ = 1 - side; ts = R.t[os_]; px = R.p[os_]; z = R.z[os_]
    i = np.searchsorted(ts, t_dec, "right"); out = []; n = 0
    while held > 1e-9 and i < len(ts) and n < maxp:
        if t_max is not None and ts[i] > t_max: break
        sp = 1.0 - px[i] - slip
        if sp >= limit - 1e-12 and (R.mid, side, int(i), "S") not in USED:
            sh = min(held, 0.5 * z[i])
            if sh >= min(MINSH, held) - 1e-9:
                out.append(dict(k="S", R=R, side=side, ts=int(ts[i]), px=sp, sh=sh, psz=float(z[i]), fr=R.fr, key=(R.mid, side, int(i), "S"))); held -= sh
        i += 1; n += 1
    return out


def leg_pnl(l):
    R = l["R"]; out = R.yf if l["side"] == 1 else 1.0 - R.yf
    f = l["sh"] * fee(l["px"], l["fr"])
    return (l["sh"] * (out - l["px"]) if l["k"] == "B" else l["sh"] * (l["px"] - out)) - f


# ---------------------------------------------------------------- partners
def partners(G, lad, R, role, cfg, other=None):
    """tokens that complete a middle with our leg (role 'U' = we hold Up(c), 'D' = Down(c)). other=(game2) for cross-game placebo."""
    res = []
    src = other if other is not None else G
    shift = (G.gs - other.gs) if other is not None else 0
    for Rj in src.lads[lad]:
        if other is None and Rj is R: continue
        if Rj.ml and not cfg.get("ml", False): continue
        if other is None:
            if role == "U" and not Rj.c > R.c: continue
            if role == "D" and not Rj.c < R.c: continue
        sj = (1 - Rj.up_side) if role == "U" else Rj.up_side   # opposite role token
        res.append((Rj, sj, shift))
    return res


def q_at(R, t, maxage):
    i = np.searchsorted(R.ts, t, "right") - 1
    if i < 0 or t - R.ts[i] > maxage: return np.nan
    return R.q[i]


def search_leg2(G, lad, R1, role, l1, cfg, other=None):
    H = cfg["H"]; eps = cfg["eps"]; d = cfg["d"]; a1 = l1["px"]; f1 = fee(a1, l1["fr"]); F = l1["ts"]
    trig = []
    for (Rj, sj, shift) in partners(G, lad, R1, role, cfg, other):
        ts = Rj.t[sj]; px = Rj.p[sj]
        i0 = np.searchsorted(ts, F - shift, "right"); i1 = np.searchsorted(ts, F + H - shift, "right")
        if i1 <= i0: continue
        u = px[i0:i1]
        ok = (u >= BAND[0]) & (u <= BAND[1]) & (a1 + f1 + u + Rj.fr * u * (1 - u) <= 1.0 + eps + 1e-12)
        for k in np.nonzero(ok)[0][:60]:
            trig.append((int(ts[i0 + k]) + shift, float(u[k]), Rj, sj, shift))
    trig.sort(key=lambda x: x[0]); l1["ntrig"] = len(trig)
    nf = -1; tries = 0
    for (T2, u, Rj, sj, shift) in trig:
        if T2 < nf: continue
        td = T2 + d
        pmax = 1.0 + eps - a1 - f1 - Rj.fr * u * (1 - u)
        lim = min(u + TOL, pmax)
        fl = buy_fill(Rj, sj, td, lim, cfg["slip"], max_sh=l1["sh"], shift=shift)
        tries += 1
        if fl: fl["shift"] = shift; return fl
        nf = td + TTL
        if tries >= 30: break
    return None


def rand_leg2(G, lad, R1, role, l1, cfg, rng, other=None):
    H = cfg["H"]; F = l1["ts"]
    cands = partners(G, lad, R1, role, cfg, other)
    if not cands: return None
    Rj, sj, shift = cands[rng.integers(len(cands))]
    tau = F + int(rng.uniform(1, H))
    ts = Rj.t[sj]; px = Rj.p[sj]
    i = np.searchsorted(ts, tau - shift, "right") - 1
    if i < 0 or (tau - shift) - ts[i] > 300: return None
    fl = buy_fill(Rj, sj, tau + cfg["d"], px[i] + TOL, cfg["slip"], max_sh=l1["sh"], shift=shift)
    if fl: fl["shift"] = shift
    return fl


def complete(G, lad, R, role, l1, cfg, games_pool, rng_seed):
    """leg-1 filled -> leg 2 / tp / exit.  returns list of legs (incl. l1)."""
    H = cfg["H"]; d = cfg["d"]; F = l1["ts"]; legs = [l1]; slip = cfg["slip"]
    plc = cfg.get("placebo")
    l2 = None
    if plc != "leg1_only":
        if plc == "rand_t":
            rng = np.random.default_rng([rng_seed, G.id, F]); l2 = rand_leg2(G, lad, R, role, l1, cfg, rng)
        elif plc == "xgame":
            rng = np.random.default_rng([rng_seed, G.id])
            oth = [g for g in games_pool if g.id != G.id and len(g.lads[lad]) >= 2]
            g2 = oth[rng.integers(len(oth))]
            l2 = search_leg2(G, lad, R, role, l1, cfg, other=g2)
        else:
            l2 = search_leg2(G, lad, R, role, l1, cfg)
    tp = cfg.get("tp")
    if tp:
        sl = sell_fill(R, l1["side"], F + d, l1["px"] + tp, l1["sh"], slip, t_max=F + H)
        if sl and abs(sum(x["sh"] for x in sl) - l1["sh"]) < 1e-6 and (l2 is None or sl[-1]["ts"] < l2["ts"]):
            return legs + sl
    if l2 is not None:
        legs.append(l2)
        rem = l1["sh"] - l2["sh"]
    else:
        rem = l1["sh"]
    if rem > 1e-9 and cfg.get("fail", "hold") == "exit":
        legs += sell_fill(R, l1["side"], F + H + d, 0.0, rem, slip)
    return legs


def package(G, strat, legs, lad, role, cfg):
    l1 = legs[0]; pnl = sum(leg_pnl(l) for l in legs)
    for l in legs: USED.add(l["key"])
    cost = sum(l["sh"] * l["px"] for l in legs if l["k"] == "B")
    buys = [l for l in legs if l["k"] == "B"]
    l2 = buys[1] if len(buys) > 1 else None
    sells = [l for l in legs if l["k"] == "S"]
    hedged = l2 is not None and l2["sh"] >= l1["sh"] - 1e-6
    hit = np.nan; impl = np.nan; netlock = False
    if l2 is not None:
        o1 = l1["R"].yf if l1["side"] == 1 else 1 - l1["R"].yf
        o2 = l2["R"].yf if l2["side"] == 1 else 1 - l2["R"].yf
        hit = float(o1 > 0.5 and o2 > 0.5)
        lo, hi = (l1["R"], l2["R"]) if role == "U" else (l2["R"], l1["R"])
        impl = q_at(lo, l2["ts"], 300) - q_at(hi, l2["ts"], 300)
        netlock = (l1["px"] + fee(l1["px"], l1["fr"]) + l2["px"] + fee(l2["px"], l2["fr"])) <= 1.0 + 1e-9
    last = max(l["ts"] for l in legs)
    capr = min(0.5 * l["psz"] / l["sh"] for l in legs if l["k"] == "B")
    return dict(strat=strat, game=G.id, date=G.date, t0=l1["ts"], t_last=last, settle=G.end, pnl=pnl, cost=cost, sh1=l1["sh"],
                n_buy=len(buys), n_sell=len(sells), hedged=hedged, one_legged=l2 is None and not sells, exited=len(sells) > 0,
                hit=hit, impl=impl, netlock=netlock, ntrig=l1.get("ntrig", -1), role=role, lad=lad, px1=l1["px"], px2=(l2["px"] if l2 else np.nan),
                sh2=(l2["sh"] if l2 else 0.0), capr=capr, rung1=l1["R"].mid, rung2=(l2["R"].mid if l2 else -1),
                legs=[dict(k=l["k"], mid=l["R"].mid, side=l["side"], ts=l["ts"], px=l["px"], sh=l["sh"], fr=l["fr"], psz=l["psz"]) for l in legs])


# ---------------------------------------------------------------- strategies
def _win(G, ts): return (ts >= G.gs) & (ts <= G.gs + WIN)


def role_of(R, side): return "U" if side == R.up_side else "D"


def strat_A(G, lad, cfg):
    d = cfg["d"]; slip = cfg["slip"]; cand = []
    rs = [R for R in G.lads[lad] if not R.ml]
    allr = G.lads[lad]
    for R in rs:
        w = _win(G, R.ts)
        if not w.any(): continue
        ts = R.ts[w]; side = R.side[w]; yp = R.yp[w]; q = R.q[w]
        tp = np.where(side == 1, yp, 1 - yp)
        role = np.where(side == R.up_side, 1, 0)   # 1 = Up token printed
        for Rj in allr:
            if Rj is R or (Rj.ml and not cfg.get("ml", False)): continue
            for rl in (1, 0):
                if rl == 1 and not Rj.c > R.c: continue
                if rl == 0 and not Rj.c < R.c: continue
                m = role == rl
                if not m.any(): continue
                sj = (1 - Rj.up_side) if rl == 1 else Rj.up_side
                tj = Rj.t[sj]
                if len(tj) == 0: continue
                tt = ts[m]; i = np.searchsorted(tj, tt, "right") - 1
                okk = i >= 0
                ic = np.maximum(i, 0)
                age = tt - tj[ic]; pj = Rj.p[sj][ic]
                p = tp[m]
                tot = p + pj + R.fr * p * (1 - p) + Rj.fr * pj * (1 - pj)
                ok = okk & (age <= 30) & (p >= BAND[0]) & (p <= BAND[1]) & (pj >= BAND[0]) & (pj <= BAND[1])
                if cfg["e_mode"] == "lock":
                    e = np.zeros(len(tt))
                else:
                    ia = np.searchsorted(Rj.ts, tt, "right") - 1; iac = np.maximum(ia, 0)
                    qj = np.where((ia >= 0) & (tt - Rj.ts[iac] <= 120), Rj.q[iac], np.nan); qr = q[m]
                    pm = (qr - qj) if rl == 1 else (qj - qr)
                    e = np.clip(np.nan_to_num(pm, nan=-1.0) - 0.01, 0, 0.04)
                ok &= tot <= 1.0 + e + 1e-12
                for k in np.nonzero(ok)[0]:
                    cand.append((int(tt[k]), float(tot[k]), float(e[k]), R, rl, int(R.up_side if rl == 1 else 1 - R.up_side), float(p[k]), Rj, sj, float(pj[k])))
    cand.sort(key=lambda x: (x[0], x[1]))
    out = []; last = {}; seen = set(); n = 0
    for (T, tot, e, R, rl, s, p, Rj, sj, pj) in cand:
        if n >= MAXPK: break
        if (T, R.mid) in seen: continue
        key = (R.mid, Rj.mid)
        if key in last and T - last[key] < COOL_A: continue
        seen.add((T, R.mid)); last[key] = T
        slack = 1.0 + e - tot; td = T + d
        la = buy_fill(R, s, td, p + slack / 2, slip)
        lb = None if cfg.get("placebo") in ("leg1_only", "rand_t", "xgame") else buy_fill(Rj, sj, td, pj + slack / 2, slip)
        if la and lb:
            m = min(la["sh"], lb["sh"]); la["sh"] = m; lb["sh"] = m
        legs = [x for x in (la, lb) if x]
        if not legs: continue
        legs.sort(key=lambda x: x["ts"]); n += 1
        l1 = legs[0]
        pk = package(G, "A", legs, lad, "U" if (la is not None and l1 is la and rl == 1) or (l1 is lb and rl == 0) else "D", cfg)
        out.append(pk)
    return out


def _events_B(G, lad, cfg):
    W = cfg.get("W", 120); J = cfg["J"]; ev = []
    for R in G.lads[lad]:
        if R.ml: continue
        ts = R.ts; ir = np.searchsorted(ts, ts - W, "right") - 1; irc = np.maximum(ir, 0)
        valid = (ir >= 0) & ((ts - W) - ts[irc] <= 600) & _win(G, ts)
        mv = R.q - R.q[irc]
        sel = valid & (np.abs(mv) >= J)
        for k in np.nonzero(sel)[0]:
            mvk = mv[k]
            role = ("D" if mvk > 0 else "U") if cfg["mode"] == "fade" else ("U" if mvk > 0 else "D")
            ev.append((int(ts[k]), R, int(R.side[k]), float(R.yp[k]), role))
    return ev


def _events_C(G, cfg):
    lad = "M"; ev = []
    ML = [R for R in G.lads["M"] if R.ml]
    if not ML: return ev
    ML = ML[0]; JL = cfg["J"]

    def qml(t):
        i = np.searchsorted(ML.ts, t, "right") - 1; ic = np.maximum(i, 0)
        return np.where((i >= 0) & (t - ML.ts[ic] <= 60), ML.q[ic], np.nan)
    for R in G.lads[lad]:
        if R.ml: continue
        ts = R.ts; ip = np.searchsorted(ts, ts - 60, "right") - 1; ipc = np.maximum(ip, 0)
        valid = (ip >= 0) & (ts - ts[ipc] <= 900) & _win(G, ts)
        if not valid.any(): continue
        qa = qml(ts); qb = qml(ts[ipc]); dml = qa - qb
        qref = R.q[ipc]; den = np.clip(qb * (1 - qb), 0.05, None)
        exp = dml * qref * (1 - qref) / den
        mv = R.q - qref
        sel = valid & (np.abs(dml) >= JL) & (np.abs(exp) >= 0.03) & (mv * np.sign(dml) <= 0.4 * np.abs(exp))
        for k in np.nonzero(sel)[0]:
            ev.append((int(ts[k]), R, int(R.side[k]), float(R.yp[k]), "U" if dml[k] > 0 else "D"))
    return ev


def strat_BC(G, lad, cfg, pool, seed=0):
    ev = _events_C(G, cfg) if cfg["strat"] == "C" else _events_B(G, lad, cfg)
    ev.sort(key=lambda x: x[0]); last = {}; out = []; n = 0; d = cfg["d"]
    for (T, R, s, yp, role) in ev:
        if n >= MAXPK: break
        if R.mid in last and T - last[R.mid] < COOL_B: continue
        last[R.mid] = T
        tp = yp if s == 1 else 1 - yp
        pr = role_of(R, s)
        est = tp if pr == role else 1.0 - tp
        if not (BAND[0] <= est <= BAND[1]): continue
        side = R.up_side if role == "U" else 1 - R.up_side
        l1 = buy_fill(R, side, T + d, est + TOL, cfg["slip"])
        if not l1: continue
        legs = complete(G, lad, R, role, l1, cfg, pool, seed)
        out.append(package(G, cfg["strat"], legs, lad, role, cfg)); n += 1
    return out


def run(games, cfg, seed=0):
    out = []
    for G in games:
        USED.clear()
        if cfg["strat"] == "A": out += strat_A(G, cfg["lad"], cfg)
        else: out += strat_BC(G, cfg["lad"], cfg, games, seed)
    return pd.DataFrame(out)
