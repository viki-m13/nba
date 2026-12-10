#!/usr/bin/env python3
"""PAPER-ONLY live recorder + paper trader for NBA Polymarket markets.  NO orders, NO wallet/keys, read-only public endpoints only.
Streams (hourly gz jsonl under /home/user/nbadata/live/<stream>/):
  clob    raw CLOB market-WS messages            "<recv_ms>\t<raw json>"
  tob     top-of-book changes                    "recv_ms,tokidx,bid,bsz,ask,asz"
  sports  Polymarket sports-WS messages (nba)    "<recv_ms>\t<raw json>"
  espn    new ESPN plays (+recv time, lag)       json
  signals paper signals + book snapshots + fills json
  xm      cross-market jump events/snapshots     json
"""
import asyncio, json, time, os, sys, math, random, traceback, collections, signal as _sig
import numpy as np, pandas as pd
from scipy.stats import norm
import websockets
from cl import *
import espn_live as E
import tm as TM, states as ST

CLOB_WS = "wss://ws-subscriptions-clob.polymarket.com/ws/market"
SPORTS_WS = "wss://sports-api.polymarket.com/ws"
STOP_FILE = f"{DATA}/STOP"
import calendar
END_UTC = calendar.timegm(time.strptime("2026-12-11 06:30", "%Y-%m-%d %H:%M"))
CAP_USD = 50.0
OFFS = [("0", 0), ("250ms", 250), ("1s", 1000), ("3s", 3000), ("15s", 15000)]
XM_OFFS = [100, 500, 1000, 3000, 10000]
ST_ = {"clob": 0, "tob": 0, "sports": 0, "sports_nba": 0, "espn_plays": 0, "polls": 0, "signals": 0, "jumps": 0, "reconnects": 0, "errors": 0}
LAST = {}
DROP = {"raw": False}
W = {k: GzRoll(k) for k in ("tob", "sports", "espn", "signals", "xm", "espn_poll")}
W["clob"] = GzRoll("clob", flush_s=30.0, level=6)
import calendar as _cal
T_FULL = _cal.timegm(time.strptime("2026-12-10 23:40", "%Y-%m-%d %H:%M"))  # full raw price_change logging only from here
LOG = open(f"{DATA}/recorder.log", "a", buffering=1)


def log(*a):
    LOG.write(time.strftime("%H:%M:%S ") + " ".join(str(x) for x in a) + "\n")


# ---------------------------------------------------------------- books
class Book:
    __slots__ = ("bids", "asks", "ts", "tob")
    def __init__(self):
        self.bids = {}; self.asks = {}; self.ts = 0; self.tob = None
    def best(self):
        b = max((p for p, s in self.bids.items() if s > 0), default=None)
        a = min((p for p, s in self.asks.items() if s > 0), default=None)
        return (b, self.bids.get(b, 0.0) if b is not None else 0.0, a, self.asks.get(a, 0.0) if a is not None else 0.0)
    def asks_sorted(self):
        return sorted((p, s) for p, s in self.asks.items() if s > 0)


BOOKS = {}      # token -> Book
TOKIDX = {}     # token -> int
TOK_MKT = {}    # token -> (game_idx, market dict, side 0/1)
GAMES = []


def fee_ps(price, rate, exp=1):
    return rate * (price * (1 - price)) ** exp


def walk(asks, limit_fn, cap_usd, rate):
    """Walk ask levels (ascending) while limit_fn(price) true, up to cap_usd notional. returns dict."""
    sh = 0.0; cost = 0.0; fee = 0.0; avail_sh = 0.0; avail_usd = 0.0
    for p, s in asks:
        if not limit_fn(p): break
        avail_sh += s; avail_usd += s * p
        if cost < cap_usd - 1e-9:
            take = min(s, (cap_usd - cost) / p)
            sh += take; cost += take * p; fee += take * fee_ps(p, rate)
    return dict(sh=round(sh, 4), cost=round(cost, 4), fee=round(fee, 5), avg=(round(cost / sh, 4) if sh else None),
                depth_sh=round(avail_sh, 2), depth_usd=round(avail_usd, 2))


def book_update(bk, ev, ts_ms):
    et = ev.get("event_type")
    changed = False
    if et == "book":
        bk.bids = {float(x["price"]): float(x["size"]) for x in ev.get("bids", [])}
        bk.asks = {float(x["price"]): float(x["size"]) for x in ev.get("asks", [])}
        changed = True
    elif et == "price_change_item":
        p = float(ev["price"]); s = float(ev["size"]); d = bk.bids if ev["side"] == "BUY" else bk.asks
        if s <= 0: d.pop(p, None)
        else: d[p] = s
        changed = True
    return changed


def on_tob(tok, bk, recv):
    t = bk.best()
    if t != bk.tob:
        bk.tob = t
        W["tob"].write(f"{recv},{TOKIDX[tok]},{'' if t[0] is None else t[0]},{t[1]:g},{'' if t[2] is None else t[2]},{t[3]:g}")
        ST_["tob"] += 1
        XM.on_tob(tok, recv, t)


def handle_clob(raw, recv):
    ST_["clob"] += 1; LAST["clob"] = recv
    if raw in ("PONG", "pong"): return
    try: msg = json.loads(raw)
    except Exception: return
    evs = msg if isinstance(msg, list) else [msg]
    for m in evs:
        if not isinstance(m, dict): continue
        et = m.get("event_type")
        if et == "book":
            tok = m.get("asset_id"); bk = BOOKS.get(tok)
            if bk is None: continue
            book_update(bk, m, recv); bk.ts = recv; on_tob(tok, bk, recv)
        elif et == "price_change" or "price_changes" in m:
            touched = set()
            for pc in m.get("price_changes", []):
                tok = pc.get("asset_id"); bk = BOOKS.get(tok)
                if bk is None: continue
                pc = dict(pc); pc["event_type"] = "price_change_item"
                book_update(bk, pc, recv); touched.add(tok)
            for tok in touched: on_tob(tok, BOOKS[tok], recv)


async def clob_shard(idx, tokens):
    backoff = 1
    while not os.path.exists(STOP_FILE):
        try:
            async with websockets.connect(CLOB_WS, user_agent_header=UA["User-Agent"], open_timeout=20, ping_interval=None, max_size=2 ** 24) as ws:
                await ws.send(json.dumps({"assets_ids": tokens, "type": "market"}))
                log("clob shard", idx, "connected", len(tokens)); backoff = 1
                last_ping = time.time()
                while not os.path.exists(STOP_FILE):
                    try:
                        raw = await asyncio.wait_for(ws.recv(), 5)
                    except asyncio.TimeoutError:
                        raw = None
                    now = time.time()
                    if now - last_ping > 8:
                        await ws.send("PING"); last_ping = now
                    if raw is None:
                        if now - LAST.get(f"clob{idx}", now) > 90 and LAST.get(f"clob{idx}"):
                            raise RuntimeError("shard stale")
                        continue
                    recv = now_ms(); LAST[f"clob{idx}"] = now
                    if isinstance(raw, bytes): raw = raw.decode()
                    if raw != "PONG":
                        if not (DROP["raw"] or time.time() < T_FULL) or ("price_changes" not in raw):
                            W["clob"].write(f"{recv}\t{raw}")
                    handle_clob(raw, recv)
        except Exception as e:
            ST_["reconnects"] += 1; log("clob shard", idx, "err", repr(e)[:200])
            await asyncio.sleep(min(30, backoff) + random.random()); backoff *= 2


async def sports_ws():
    backoff = 1
    ids = {str(g["poly_game_id"]) for g in GAMES}; slugs = {g["slug"] for g in GAMES}
    while not os.path.exists(STOP_FILE):
        try:
            async with websockets.connect(SPORTS_WS, user_agent_header=UA["User-Agent"], open_timeout=20, ping_interval=20, max_size=2 ** 24) as ws:
                log("sports ws connected"); backoff = 1
                while not os.path.exists(STOP_FILE):
                    raw = await asyncio.wait_for(ws.recv(), 120)
                    recv = now_ms(); ST_["sports"] += 1
                    if isinstance(raw, bytes): raw = raw.decode()
                    if raw == "ping" or raw == "PING":
                        await ws.send("pong"); continue
                    try: m = json.loads(raw)
                    except Exception: continue
                    ms = m if isinstance(m, list) else [m]
                    for x in ms:
                        if not isinstance(x, dict): continue
                        if x.get("leagueAbbreviation") == "nba" or str(x.get("gameId")) in ids or x.get("slug") in slugs:
                            W["sports"].write(f"{recv}\t{json.dumps(x, separators=(',', ':'))}"); ST_["sports_nba"] += 1; LAST["sports_nba"] = recv
        except Exception as e:
            ST_["reconnects"] += 1; log("sports ws err", repr(e)[:200])
            await asyncio.sleep(min(30, backoff) + random.random()); backoff *= 2


# ---------------------------------------------------------------- cross-market engine
class Fam:
    def __init__(self, gi, key):
        self.gi = gi; self.key = key; self.rungs = []; self.last_jump = 0; self.main = None; self.main_ts = 0
class XMEngine:
    HOLD_MS = 4000
    def __init__(self):
        self.fams = {}; self.tok2fam = {}; self.hist = {}   # yes_token -> deque[(ts, mid)]
        self.jid = 0; self.cache = {}
    def setup(self, games):
        for gi, g in enumerate(games):
            for m in g["markets"]:
                typ = m["market_type"]; fam = {"moneyline": "m", "spread": "m", "total": "t", "1h_moneyline": "m1", "1h_spread": "m1", "1h_total": "t1"}[typ]
                home_yes = (m["yes_team"] == g["home"]) if m["yes_team"] else None
                if typ.endswith("moneyline"): thr = 0.0
                elif typ.endswith("spread"): thr = -m["line"] if home_yes else m["line"]
                else: thr = float(m["line"])
                F = self.fams.setdefault((gi, fam), Fam(gi, fam))
                r = dict(m=m, thr=thr, home_yes=home_yes, total=typ.endswith("total"), is_ml=typ.endswith("moneyline"), yt=m["yes_token"], nt=m["no_token"])
                F.rungs.append(r); self.tok2fam[m["yes_token"]] = (F, r); self.hist[m["yes_token"]] = collections.deque(maxlen=60)
    @staticmethod
    def mid(t):
        b, bs, a, as_ = t
        if b is None or a is None or a - b > 0.06 or a <= b - 1e-9: return None
        return (a + b) / 2
    def mid_at(self, tok, ts):
        h = self.hist[tok]
        v = None
        for t_, m_ in h:
            if t_ <= ts: v = m_
            else: break
        if v is None and h and h[0][0] > ts: v = h[0][1] if False else None
        return v
    def qmid(self, r, m):  # P(home_margin > thr) or P(total > thr) implied by yes mid
        if m is None: return None
        return m if (r["total"] or r["home_yes"] is not False) else 1 - m
    def on_tob(self, tok, recv, t):
        e = self.tok2fam.get(tok)
        if e is None: return
        F, r = e
        mid = self.mid(t)
        h = self.hist[tok]
        if mid is None: return
        if h and abs(h[-1][1] - mid) < 1e-9: return
        h.append((recv, mid))
        # driver?  ML always; otherwise the rung nearest 0.5 (as of 1.5s ago), refreshed every 1.5 s
        if recv - F.main_ts > 1500:
            best = None
            for rr in F.rungs:
                if rr["is_ml"]: continue
                mm = self.mid_at(rr["yt"], recv - 1000)
                if mm is None: continue
                q = self.qmid(rr, mm)
                if q is None: continue
                d = abs(q - 0.5)
                if best is None or d < best[0]: best = (d, rr)
            F.main = best[1] if best else None; F.main_ts = recv
        if not (r["is_ml"] or r is F.main): return
        if recv - F.last_jump < self.HOLD_MS: return
        old = self.mid_at(tok, recv - 1000)
        if old is None: return
        if abs(mid - old) >= 0.03:
            F.last_jump = recv
            try: self.jump(F, r, recv, old, mid)
            except Exception as ex: log("xm jump err", repr(ex), traceback.format_exc()[-400:]); ST_["errors"] += 1
    def jump(self, F, drv, recv, old_mid, new_mid):
        ref = recv - 1000
        pts = []
        for rr in F.rungs:
            q = self.qmid(rr, self.mid_at(rr["yt"], ref) if rr is not drv else old_mid)
            if q is not None and 0.04 <= q <= 0.96: pts.append((rr["thr"], norm.ppf(q)))
        if len(pts) < 4: return
        x = np.array([p[0] for p in pts]); z = np.array([p[1] for p in pts])
        if np.ptp(x) < 1e-9: return
        s, c = np.polyfit(x, z, 1)
        if s >= 0: return
        sig = -1 / s; mu = c * sig
        lo, hi = (2.0, 40.0)
        if not (lo <= sig <= hi): return
        rms = float(np.sqrt(np.mean((z - (s * x + c)) ** 2)))
        qd_new = self.qmid(drv, new_mid)
        if qd_new is None or not (0.005 < qd_new < 0.995): return
        mu_new = drv["thr"] + sig * norm.ppf(qd_new)
        self.jid += 1; jid = f"{F.gi}_{F.key}_{recv}"
        ent = []
        for rr in F.rungs:
            if rr is drv: continue
            mm = self.mid_at(rr["yt"], ref)
            q0 = self.qmid(rr, mm)
            if q0 is None: continue
            dq = norm.cdf((mu_new - rr["thr"]) / sig) - norm.cdf((mu - rr["thr"]) / sig)
            qv = min(0.999, max(0.001, q0 + dq))
            vy = qv if (rr["total"] or rr["home_yes"] is not False) else 1 - qv
            ent.append((rr, mm, vy))
        W["xm"].write(json.dumps(dict(k="jump", jid=jid, t=recv, game=GAMES[F.gi]["slug"], fam=F.key, drv=drv["m"]["market_id"], drv_type=drv["m"]["market_type"],
                                       old=round(old_mid, 4), new=round(new_mid, 4), sigma=round(sig, 3), mu=round(mu, 3), mu_new=round(mu_new, 3), rms=round(rms, 3), n_fit=len(pts),
                                       rungs=[[rr["m"]["market_id"], None if mm is None else round(mm, 4), round(vy, 4)] for rr, mm, vy in ent]), separators=(",", ":")))
        ST_["jumps"] += 1
        loop = asyncio.get_event_loop()
        for off in XM_OFFS:
            loop.call_later(off / 1000.0, self.snap, jid, F.gi, off, ent, recv)
    def snap(self, jid, gi, off, ent, t_j):
        now = now_ms(); out = []; n_ex = 0
        for rr, mm, vy in ent:
            m = rr["m"]; rate = m["fee_rate"]
            for side, tok, v in ((0, rr["yt"], vy), (1, rr["nt"], 1 - vy)):
                bk = BOOKS.get(tok)
                if not bk: continue
                asks = bk.asks_sorted()
                if not asks: continue
                n_ex += 1
                a, asz = asks[0]
                lim = lambda p, v=v, rate=rate: p + fee_ps(p, rate) <= v - 0.01 + 1e-9
                if a + fee_ps(a, rate) <= v - 0.0 - 1e-9:   # at least net-positive vs implied: record
                    w = walk(asks, lim, CAP_USD, rate)
                    out.append([m["market_id"], side, a, round(asz, 1), round(v, 4), w["sh"], w["cost"], w["fee"], w["depth_usd"]])
        W["xm"].write(json.dumps(dict(k="snap", jid=jid, off=off, t=now, lag=now - t_j - off, n=n_ex, buys=out), separators=(",", ":")))


XM = XMEngine()


# ---------------------------------------------------------------- paper trader (ESPN-driven signals)
THR = {}   # (market_id,side,cfg) -> state
CFG = {"C1": dict(types={"total", "spread", "1h_moneyline", "1h_spread", "1h_total"}, pmin=0.97, edge=0.01, exact=False),
       "C2": dict(types={"moneyline", "spread", "total", "1h_moneyline", "1h_spread", "1h_total"}, pmin=0.95, edge=0.02, exact=False),
       "C3": dict(types={"moneyline", "spread", "total", "1h_moneyline", "1h_spread", "1h_total"}, pmin=0.99, edge=0.005, exact=True)}
TMM = {"cache": None}
_orig_load = TM.load
def _cached_load(*a, **k):
    if TMM["cache"] is None: TMM["cache"] = _orig_load(*a, **k)
    return TMM["cache"]
TM.load = _cached_load


def snapshot_signal(sid, tok, limit, rate, label, t_sig):
    bk = BOOKS.get(tok); now = now_ms()
    if bk is None:
        rec = dict(k="snap", sid=sid, off=label, t=now, nobook=True)
    else:
        asks = bk.asks_sorted(); b = bk.best()
        w = walk(asks, lambda p: p <= limit + 1e-9, CAP_USD, rate)
        rec = dict(k="snap", sid=sid, off=label, t=now, lag=now - t_sig, ask=asks[0][0] if asks else None, ask_sz=round(asks[0][1], 1) if asks else None,
                   bid=b[0], bid_sz=b[1], lv=[[p, round(s, 1)] for p, s in asks[:6]], fill=w, age_ms=(now - bk.ts) if bk.ts else None)
    W["signals"].write(json.dumps(rec, separators=(",", ":")))
    return rec


def process_new_plays(gi, S, new_idx, t_seen):
    """CPU part (run in thread): model probabilities for new plays -> list of signal candidates."""
    g = GAMES[gi]
    mk = g["_mk"]
    Sn = S.iloc[new_idx]
    panel = ST.build_panel(mk, S.iloc[new_idx], kinds=("moneyline", "spread", "total", "1h_moneyline", "1h_spread", "1h_total"))
    return panel


async def on_new_plays(gi, S, new_idx, t_seen):
    g = GAMES[gi]
    try:
        panel = await asyncio.to_thread(process_new_plays, gi, S, new_idx, t_seen)
    except Exception as ex:
        log("panel err", g["slug"], repr(ex), traceback.format_exc()[-600:]); ST_["errors"] += 1; return
    if panel is None or not len(panel): return
    mid2m = {m["market_id"]: m for m in g["markets"]}
    # per play row: panel.si indexes into the passed frame (which is S.iloc[new_idx]) -> map to play ids
    Snew = S.iloc[new_idx].reset_index(drop=True)
    panel = panel[panel.p.notna()]
    loop = asyncio.get_event_loop()
    for r in panel.itertuples():
        m = mid2m.get(int(r.market_id)); p = float(r.p)
        play = Snew.iloc[int(r.si)]
        for side, pr in ((0, p), (1, 1 - p)):
            for cfg, c in CFG.items():
                if m["market_type"] not in c["types"] or pr < c["pmin"] - 1e-12: continue
                if c["exact"] and not r.exact: continue
                key = (m["market_id"], side, cfg)
                st = THR.setdefault(key, dict(n=0, last=0, filled=False))
                if st["filled"] or st["n"] >= 8 or (st["n"] and t_seen - st["last"] < 20000): continue
                st["n"] += 1; st["last"] = t_seen
                tok = m["yes_token"] if side == 0 else m["no_token"]
                limit = round(min(pr - c["edge"], 0.99), 4)
                sid = f"{m['market_id']}_{side}_{cfg}_{int(play.ord)}"
                wc = None if pd.isna(play.wallclock_ms) else int(play.wallclock_ms)
                W["signals"].write(json.dumps(dict(k="sig", sid=sid, cfg=cfg, t=t_seen, game=g["slug"], market_id=m["market_id"], mtype=m["market_type"], line=m["line"],
                                                    yes_team=m["yes_team"], side=side, tok=tok, p=round(pr, 5), exact=bool(r.exact), limit=limit, fee_rate=m["fee_rate"],
                                                    play_ord=int(play.ord), play_wc=wc, play_text=play.text, period=int(play.period), clock=float(play.clock_s),
                                                    hs=float(play.home_score), as_=float(play.away_score), status=play.game_status, final=bool(play.is_last)), separators=(",", ":")))
                ST_["signals"] += 1
                rec = snapshot_signal(sid, tok, limit, m["fee_rate"], "0", t_seen)
                if rec.get("fill", {}).get("sh", 0) > 0 and cfg == "C1": st["filled"] = True
                for lab, o in OFFS[1:]:
                    loop.call_later(o / 1000.0, snapshot_signal, sid, tok, limit, m["fee_rate"], lab, t_seen)
                if wc is not None:
                    d = wc + 16000 - now_ms()
                    loop.call_later(max(0, d) / 1000.0, snapshot_signal, sid, tok, limit, m["fee_rate"], "wc+16s", t_seen)


async def espn_game(gi):
    g = GAMES[gi]; eid = str(g["espn_id"])
    start = pd.Timestamp(g["start"]).timestamp()
    seen = set(); n_post = 0; first = True
    while not os.path.exists(STOP_FILE):
        now = time.time()
        if now < start - 1800:
            await asyncio.sleep(min(300, start - 1800 - now) + random.random()); continue
        try:
            j, t_req, t_rcv, hd = await asyncio.to_thread(E.fetch_summary, eid)
            ST_["polls"] += 1; LAST["espn"] = t_rcv
            name, state, done = E.status_of(j)
            S = await asyncio.to_thread(E.build_S, j, g)
            W["espn_poll"].write(json.dumps(dict(game=g["slug"], t=t_rcv, req=t_req, st=name, n=0 if S is None else len(S), age=hd.get("age"), date=hd.get("date"), lm=hd.get("last-modified")), separators=(",", ":")))
            if S is not None:
                new_idx = [i for i in range(len(S)) if int(S.ord[i]) not in seen]
                for i in new_idx: seen.add(int(S.ord[i]))
                if new_idx:
                    for i in new_idx:
                        pl = S.iloc[i]
                        wc = None if pd.isna(pl.wallclock_ms) else int(pl.wallclock_ms)
                        W["espn"].write(json.dumps(dict(game=g["slug"], espn_id=eid, recv=t_rcv, req=t_req, ord=int(pl.ord), seq=int(pl.seq), period=int(pl.period), clock=float(pl.clock_s),
                                                        wc=wc, hs=float(pl.home_score), as_=float(pl.away_score), type=pl.type_text, text=pl.text, scoring=bool(pl.scoring_play),
                                                        lag_ms=None if wc is None else t_rcv - wc, backfill=bool(first and wc is not None and t_rcv - wc > 120000), age=hd.get("age")), separators=(",", ":")))
                    ST_["espn_plays"] += len(new_idx)
                    live_idx = [i for i in new_idx if not (first and not pd.isna(S.wallclock_ms[i]) and t_rcv - S.wallclock_ms[i] > 120000)]
                    if live_idx and state in ("in", "post"):
                        await on_new_plays(gi, S, live_idx, t_rcv)
                first = False
            if state == "post" or done:
                n_post += 1
                if n_post > 4: log("espn game done", g["slug"]); return
                await asyncio.sleep(10); continue
            await asyncio.sleep((2.5 if state == "in" else 10) + random.random() * 0.4)
        except Exception as ex:
            ST_["errors"] += 1; log("espn err", g["slug"], repr(ex)[:200]); await asyncio.sleep(5)


async def status_loop():
    while True:
        for w in W.values():
            try: w.flush()
            except Exception as e: log("flush err", e)
        st = dict(ts=now_ms(), utc=time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime()), counts=ST_,
                  age_s={k: round((now_ms() - v) / 1000, 1) for k, v in LAST.items() if k in ("clob", "espn", "sports_nba")},
                  n_books=len(BOOKS), n_books_with_data=sum(1 for b in BOOKS.values() if b.tob is not None), pid=os.getpid())
        json.dump(st, open(f"{DATA}/recorder_status.json.tmp", "w")); os.replace(f"{DATA}/recorder_status.json.tmp", f"{DATA}/recorder_status.json")
        DROP["raw"] = os.path.exists(f"{DATA}/DROP_RAW")
        if time.time() > END_UTC: open(STOP_FILE, "a").close()
        if os.path.exists(STOP_FILE): break
        await asyncio.sleep(20)


async def main():
    global GAMES
    GAMES = json.load(open(f"{DATA}/tonight.json"))
    toks = []
    for gi, g in enumerate(GAMES):
        rows = []
        for m in g["markets"]:
            for side, t in ((0, m["yes_token"]), (1, m["no_token"])):
                BOOKS[t] = Book(); TOKIDX[t] = len(TOKIDX); TOK_MKT[t] = (gi, m, side); toks.append(t)
            rows.append(dict(market_id=m["market_id"], market_type=m["market_type"], line=m["line"], yes_team=m["yes_team"], home=g["home"], espn_event_id=str(g["espn_id"])))
        g["_mk"] = pd.DataFrame(rows)
    inv = [None] * len(TOKIDX)
    for t, i in TOKIDX.items(): inv[i] = t
    json.dump(inv, open(f"{DATA}/tokens.json", "w"))
    XM.setup(GAMES)
    TM.load()
    log("start", len(GAMES), "games", len(BOOKS), "tokens")
    tasks = []
    per = {}
    for gi, g in enumerate(GAMES):
        per[gi] = [t for m in g["markets"] for t in (m["yes_token"], m["no_token"])]
    for gi, tk in per.items():
        for a in range(0, len(tk), 300):
            tasks.append(asyncio.create_task(clob_shard(f"{gi}.{a}", tk[a:a + 300])))
    tasks.append(asyncio.create_task(sports_ws()))
    for gi in range(len(GAMES)): tasks.append(asyncio.create_task(espn_game(gi)))
    tasks.append(asyncio.create_task(status_loop()))
    await asyncio.gather(status_loop_wait(tasks[-1]))
    for t in tasks: t.cancel()
    for w in W.values(): w.flush()
    log("recorder exit")


async def status_loop_wait(t):
    await t


if __name__ == "__main__":
    asyncio.run(main())
