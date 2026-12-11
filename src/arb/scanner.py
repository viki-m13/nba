#!/usr/bin/env python3
"""PAPER-ONLY live scanner for locked-profit ("definitive") structures on Polymarket order books.

  * No orders, no wallets, no keys, no authenticated endpoints: only public GET/POST /books + Gamma reads.
  * Universe refreshed every 30 min in a subprocess (universe.py).  Books polled in /books batches.
  * Every opportunity episode is logged with first/last-seen, profit, size, fees, rechecks.
Run via run_forever.sh (nohup + auto-restart).
"""
import os, sys, time, json, gzip, pickle, threading, subprocess, shutil, traceback, random, collections, heapq, math
import numpy as np
import requests

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from core import fee_per_share, parse_book, walk, NEAR_MAX_COST

UA = "research-client/1.0"
CLOB = "https://clob.polymarket.com"
DATA = os.environ.get("ARB_DATA", "/home/user/nbadata/arb")
SRC = os.path.dirname(os.path.abspath(__file__))
UPKL = os.path.join(DATA, "universe.pkl")
OPPS = os.path.join(DATA, "opps.jsonl")
STATUS = os.path.join(DATA, "status.json")
CKPT = os.path.join(DATA, "checkpoint.json")
SNAPDIR = os.path.join(DATA, "snapshots")
LOG = os.path.join(DATA, "scanner.log")

RATE = float(os.environ.get("ARB_RATE", 16))          # global /books requests per second (limit is 50/s = 500 per 10 s)
WORKERS = int(os.environ.get("ARB_WORKERS", 8))
BATCH = 480
HOT_IV, NEAR_IV, WARM_IV, COLD_IV = 5.0, 10.0, 80.0, 900.0
SKEW_MAX = 20.0
STALE_MAX = 90.0
UNIVERSE_EVERY = 1800
FREE_STOP_GB = 1.2
DATA_CAP_MB = 780
CHK_OFFS = [0.26, 1.05, 2.6, 5.1, 10.5, 30.0, 60.0, 120.0]
MIN_NEAR_DOLLARS = 0.25
LOCK = threading.RLock()
STOP = threading.Event()


def log(*a):
    line = time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime()) + " " + " ".join(str(x) for x in a)
    try:
        with open(LOG, "a") as f:
            f.write(line + "\n")
    except Exception:
        pass


# ------------------------------------------------------------------ rate limiting / http
class Limiter:
    def __init__(self, rate):
        self.rate = rate
        self.next = 0.0
        self.lock = threading.Lock()
        self.penalty_until = 0.0

    def wait(self):
        with self.lock:
            now = time.time()
            r = self.rate * (0.4 if now < self.penalty_until else 1.0)
            t = max(now, self.next)
            self.next = t + 1.0 / r
        d = t - now
        if d > 0:
            time.sleep(d)

    def penalize(self, secs=60):
        self.penalty_until = time.time() + secs


LIM = Limiter(RATE)                                          # /books
RATE_P = float(os.environ.get("ARB_RATE_P", 24))              # /prices has its own 500 req/10s bucket
LIMP = Limiter(RATE_P)
CNT = collections.Counter()
_tls = threading.local()


def session():
    s = getattr(_tls, "s", None)
    if s is None:
        s = requests.Session()
        s.headers["User-Agent"] = UA
        ad = requests.adapters.HTTPAdapter(pool_connections=2, pool_maxsize=2)
        s.mount("https://", ad)
        _tls.s = s
    return s


def fetch_books(toks):
    """POST /books. Returns (t_snap, list_of_books) ; t_snap = midpoint of request (server snapshot time ~)."""
    for attempt in range(5):
        LIM.wait()
        t0 = time.time()
        try:
            r = session().post(CLOB + "/books", json=[{"token_id": t} for t in toks], timeout=30)
        except Exception as e:
            CNT["http_err"] += 1
            time.sleep(1 + attempt)
            continue
        t1 = time.time()
        CNT["req"] += 1
        if r.status_code == 429:
            CNT["429"] += 1
            LIM.penalize(60)
            ra = r.headers.get("Retry-After")
            time.sleep(float(ra) if ra and ra.replace(".", "").isdigit() else 2 ** attempt)
            continue
        if r.status_code != 200:
            CNT["http_%d" % r.status_code] += 1
            time.sleep(1 + attempt)
            continue
        try:
            js = r.json()
        except Exception:
            CNT["json_err"] += 1
            continue
        CNT["ok"] += 1
        CNT["bytes"] += len(r.content)
        return (t0 + t1) / 2.0, t1 - t0, js
    return None, None, None


def fetch_prices(toks):
    """POST /prices (BUY+SELL per token).  EMPIRICAL: 'BUY' value == best BID, 'SELL' value == best ASK (verified vs /books)."""
    body = []
    for t in toks:
        body.append({"token_id": t, "side": "BUY"})
        body.append({"token_id": t, "side": "SELL"})
    for attempt in range(5):
        LIMP.wait()
        t0 = time.time()
        try:
            r = session().post(CLOB + "/prices", json=body, timeout=30)
        except Exception:
            CNT["http_err"] += 1
            time.sleep(1 + attempt)
            continue
        t1 = time.time()
        CNT["preq"] += 1
        if r.status_code == 429:
            CNT["429"] += 1
            LIMP.penalize(60)
            time.sleep(2 ** attempt)
            continue
        if r.status_code != 200:
            CNT["phttp_%d" % r.status_code] += 1
            time.sleep(1 + attempt)
            continue
        try:
            js = r.json()
        except Exception:
            CNT["json_err"] += 1
            continue
        CNT["pbytes"] += len(r.content)
        return (t0 + t1) / 2.0, t1 - t0, js
    return None, None, None


# ------------------------------------------------------------------ universe state
class Uni:
    pass


U = None                  # current Uni
books = {}                # tok -> (t_snap, ts_ms, asks, bids, minsize)   (full books)
sp = {}                   # tok -> (t, best_ask|None, best_bid|None)                (cheap /prices screen)
PROMO = {}                # tok -> last promote time
PROMO_Q = collections.OrderedDict()
tok_structs = {}          # tok -> list of struct ids
batches = []              # list of dict(toks, tier, last, iv, busy)
sweep_done = {"boot": False}
last_repack = 0.0


def load_universe(path):
    global U
    with open(path, "rb") as f:
        raw = pickle.load(f)
    u = Uni()
    u.built = raw["built"]
    u.M, u.E, u.chunks = raw["M"], raw["E"], raw["chunks"]
    M, E = u.M, u.E
    u.tokfe, u.tokmi = {}, {}
    ts = collections.defaultdict(list)
    for mi, m in enumerate(M):
        for k in (0, 1):
            t = m["t"][k]
            u.tokfe[t] = m["fe"]
            u.tokmi[t] = mi
            ts[t].append(("T1", m["c"] or str(mi), mi))
    u.negsets = {}
    for ns in raw["negsets"]:
        ev = E[ns["ei"]]
        mis = ns["mis"]
        p0 = [M[i]["p0"] for i in mis]
        sane = all(p is not None for p in p0) and 0.90 <= sum(p0) <= 1.12
        sid = "T2|" + ev["slug"]
        u.negsets[sid] = dict(sid=sid, ei=ns["ei"], mis=mis, sane=sane, p0sum=(sum(p for p in p0 if p is not None)))
        for i in mis:
            for k in (0, 1):
                ts[M[i]["t"][k]].append(("T2", sid, None))
    u.axes = {}
    for a in raw["axes"]:
        items = a["items"]
        sid = "T3|" + a["key"]
        thr = np.array([x[0] for x in items])
        u.axes[sid] = dict(sid=sid, ei=a["ei"], kind=a["kind"], thr=thr, tu=[x[1] for x in items], td=[x[2] for x in items],
                           mi=[x[3] for x in items])
        for x in items:
            ts[x[1]].append(("T3", sid, None))
            ts[x[2]].append(("T3", sid, None))
    # dedupe struct refs per token
    u.tok_structs = {}
    for t, lst in ts.items():
        seen, out = set(), []
        for kind, sid, mi in lst:
            if sid in seen:
                continue
            seen.add(sid)
            out.append((kind, sid, mi))
        u.tok_structs[t] = out
    # hotness
    now = time.time()
    u.evtier = []
    for ev in E:
        st = ev["start"]
        tier = None
        if ev["sport"] and st:
            if ev["sport"] == "nba" and now - 8 * 3600 <= st <= now + 20 * 3600:
                tier = "hot"
            elif now - 4 * 3600 <= st <= now + 3 * 3600:
                tier = "near"
        u.evtier.append(tier)
    return u


def swap_universe(path):
    global U, tok_structs, last_repack
    u = load_universe(path)
    with LOCK:
        U = u
        tok_structs = u.tok_structs
        # drop books for tokens no longer in universe
        for t in list(books.keys()):
            if t not in u.tokmi:
                del books[t]
        repack(initial=not sweep_done["boot"])
    log("universe loaded: markets=%d axes=%d negsets=%d chunks=%d batches=%d" % (len(u.M), len(u.axes), len(u.negsets), len(u.chunks), len(batches)))


CORE_T = ("moneyline", "spreads", "totals", "team_totals")


def is_core(m):
    t = m["typ"]
    return t is not None and (t in CORE_T or t.startswith("first_half") or (len(t) > 3 and t[0] == "q" and t[1].isdigit() and t[2] == "_"))


def repack(initial=False):
    """build fetch batches: hot-core markets -> full books (5 s); everything else -> cheap /prices screen + promote-to-books."""
    global batches, last_repack
    old = {(b["mode"], tuple(b["toks"][:3])): b for b in batches}
    lists = {"hot_books": [], "hot_px": [], "near_px": [], "warm_px": []}
    M = U.M
    for c in U.chunks:
        tier = U.evtier[c["ei"]]
        if tier == "hot":
            core = [t for mi in c["mis"] if is_core(M[mi]) for t in M[mi]["t"]]
            rest = [t for mi in c["mis"] if not is_core(M[mi]) for t in M[mi]["t"]]
            if core:
                lists["hot_books"].append(core)
            if rest:
                lists["hot_px"].append(rest)
        else:
            toks = [t for mi in c["mis"] for t in M[mi]["t"]]
            lists["near_px" if tier == "near" else "warm_px"].append(toks)
    cfg = {"hot_books": ("books", "hot", HOT_IV, BATCH), "hot_px": ("px", "hot", HOT_IV, 250), "near_px": ("px", "near", NEAR_IV, 250),
           "warm_px": ("px", "warm", WARM_IV, 250)}
    nb = []
    for name, lst in lists.items():
        mode, tier, iv, cap = cfg[name]
        cur = []
        for toks in lst:
            if cur and len(cur) + len(toks) > cap:
                nb.append(dict(toks=cur, mode=mode, tier=tier, iv=iv, last=0.0, busy=False))
                cur = []
            while len(toks) > cap:
                nb.append(dict(toks=toks[:cap], mode=mode, tier=tier, iv=iv, last=0.0, busy=False))
                toks = toks[cap:]
            cur = cur + toks
        if cur:
            nb.append(dict(toks=cur, mode=mode, tier=tier, iv=iv, last=0.0, busy=False))
    for b in nb:
        o = old.get((b["mode"], tuple(b["toks"][:3])))
        if o is not None and len(o["toks"]) == len(b["toks"]):
            b["last"] = o["last"]
    batches = nb
    last_repack = time.time()
    log("repack:", {k: sum(len(x) for x in v) for k, v in lists.items()}, "batches", len(nb))


def pick_batch():
    now = time.time()
    best, br = None, 1.0
    for b in batches:
        if b["busy"]:
            continue
        r = (now - b["last"]) / b["iv"] if b["last"] > 0 else 1e6 * (3 if b["tier"] == "hot" else 1)
        if r > br:
            best, br = b, r
    if best is not None:
        best["busy"] = True
    return best


def promote(toks, now):
    with LOCK:
        for t in toks:
            if now - PROMO.get(t, 0) < 4.0:
                continue
            PROMO[t] = now
            PROMO_Q[t] = now


def take_promo(n=BATCH):
    with LOCK:
        out = []
        while PROMO_Q and len(out) < n:
            t, _ = PROMO_Q.popitem(last=False)
            out.append(t)
        if len(PROMO) > 200000:
            PROMO.clear()
        return out


# ------------------------------------------------------------------ opportunity tracker
class Tracker:
    def __init__(self):
        self.opps = {}
        self.by_struct = collections.defaultdict(set)
        self.pending = []
        self.ctr = collections.Counter()
        self.lock = threading.RLock()
        self.fh = open(OPPS, "a", buffering=1)

    def w(self, rec):
        self.fh.write(json.dumps(rec, separators=(",", ":")) + "\n")

    def update(self, struct, found, now):
        with self.lock:
            op = self.by_struct[struct]
            for k, d in found.items():
                rec = self.opps.get(k)
                if rec is None:
                    rec = dict(key=k, struct=struct, first=now, last=now, n_obs=1, start_est=d["start_est"], d0=d, dmax=d,
                               chk=[], next_chk=now + (CHK_OFFS[0] if d["variant"] == "locked" else CHK_OFFS[1]), chk_i=0,
                               variant=d["variant"], typ=d["typ"], tfirst_wall=now)
                    self.opps[k] = rec
                    op.add(k)
                    self.ctr["open_" + d["typ"] + "_" + d["variant"]] += 1
                    if d["variant"] == "locked":
                        self.w(dict(ev="open", key=k, t=now, typ=d["typ"], cat=d["cat"], profit=round(d["profit"], 4), shares=round(d["shares"], 2),
                                    pct=round(d["pct"], 5), legs=d["nlegs"], title=d["title"][:80]))
                else:
                    rec["last"] = now
                    rec["n_obs"] += 1
                    rec["last_d"] = d
                    if d["profit"] > rec["dmax"]["profit"]:
                        rec["dmax"] = d
            for k in list(op):
                if k not in found:
                    rec = self.opps.pop(k, None)
                    op.discard(k)
                    if rec is not None:
                        rec["vanish_obs"] = now
                        rec["closed_wall"] = time.time()
                        rec["reason"] = "gone"
                        self.pending.append(rec)

    def close_struct_gone(self, valid_structs):
        with self.lock:
            for s in list(self.by_struct.keys()):
                if s not in valid_structs and self.by_struct[s]:
                    for k in list(self.by_struct[s]):
                        rec = self.opps.pop(k, None)
                        if rec:
                            rec["vanish_obs"] = None
                            rec["closed_wall"] = time.time()
                            rec["reason"] = "struct_gone"
                            self.pending.append(rec)
                    self.by_struct[s].clear()

    def flush(self, force=False):
        with self.lock:
            now = time.time()
            keep = []
            for rec in self.pending:
                if force or now - rec["closed_wall"] >= 1.5:
                    self.write_close(rec)
                else:
                    keep.append(rec)
            self.pending = keep

    def write_close(self, rec):
        d0, dm = rec["d0"], rec["dmax"]
        out = dict(ev="close", key=rec["key"], variant=rec["variant"], typ=rec["typ"], cat=d0["cat"], title=d0["title"][:100],
                   first=rec["first"], last=rec["last"], vanish_obs=rec.get("vanish_obs"), start_est=rec["start_est"],
                   n_obs=rec["n_obs"], reason=rec["reason"], nlegs=d0["nlegs"],
                   first_obs=self.slim(d0), max_obs=self.slim(dm), chk=rec["chk"], leg_px_first=d0["px_first"],
                   leg_ts_first=d0["leg_ts"], end_ts=d0.get("end_ts"), realize=d0.get("realize"), skew=d0.get("skew"),
                   fee_desc=d0.get("fee_desc"), extra=d0.get("extra"))
        self.w(out)

    @staticmethod
    def slim(d):
        return {k: (round(v, 5) if isinstance(v, float) else v) for k, v in d.items()
                if k in ("profit", "shares", "capital", "pct", "fees", "ev_ps", "ev_total", "m0", "pmid", "leg_cost", "minshares")}

    def checkpoint(self):
        with self.lock:
            snap = [dict(key=r["key"], first=r["first"], last=r["last"], typ=r["typ"], variant=r["variant"], d0=Tracker.slim(r["d0"]),
                         dmax=Tracker.slim(r["dmax"]), cat=r["d0"]["cat"], title=r["d0"]["title"][:80], start_est=r["start_est"],
                         n_obs=r["n_obs"], chk=r["chk"], leg_px_first=r["d0"]["px_first"], leg_ts_first=r["d0"]["leg_ts"],
                         end_ts=r["d0"].get("end_ts"), nlegs=r["d0"]["nlegs"]) for r in self.opps.values()]
        tmp = CKPT + ".tmp"
        with open(tmp, "w") as f:
            json.dump(snap, f)
        os.replace(tmp, CKPT)


TR = None


# ------------------------------------------------------------------ evaluation
def L(asks_or_bids, fe, sell=False):
    return dict(lv=asks_or_bids, sell=sell, fe=fe)


def fresh(bs, now):
    ts = [b[0] for b in bs]
    if now - min(ts) > STALE_MAX and False:
        return None
    sk = max(ts) - min(ts)
    if sk > SKEW_MAX:
        return None
    return sk


def make_opp(typ, variant, cat, title, toks, sells, bks, fes, r, V, end_ts, realize, extra=None, ev_ps=None, pmid=None, m0=None):
    if r is None or r["shares"] <= 0 or r["profit"] <= 0:
        CNT["sub_zero"] += 1
        return None
    ms = max(b[4] for b in bks)
    if r["shares"] + 1e-9 < ms:
        CNT["sub_min_" + typ] += 1
        return None
    if any(c < 1.0 - 1e-9 for c in r["leg_cost"]):
        CNT["sub_dollar_" + typ] += 1
        return None
    if variant == "near" and r["profit"] < MIN_NEAR_DOLLARS:
        CNT["near_dust"] += 1
        return None
    cap = max(r["capital"], 1e-9)
    d = dict(typ=typ, variant=variant, cat=cat, title=title, toks=toks, sells=sells, nlegs=len(toks), profit=r["profit"], shares=r["shares"],
             capital=cap, pct=r["profit"] / cap, fees=r["fees"], px_first=r["px_first"], leg_ts=[b[1] for b in bks],
             start_est=max(b[1] for b in bks) / 1000.0, end_ts=end_ts, realize=realize, skew=None, V=V, extra=extra,
             fee_desc=[list(f[:3]) for f in fes], minshares=ms, leg_cost=[round(c, 3) for c in r["leg_cost"]])
    if ev_ps is not None:
        d["ev_ps"] = ev_ps
        d["ev_total"] = r["profit"]
        d["pmid"] = pmid
        d["m0"] = m0
    return d


def end_of_market(m, ev):
    if ev.get("sport") and m.get("gst"):
        return m["gst"] + 3 * 3600
    return m.get("end") or ev.get("end")


def eval_t1(mi, now):
    m = U.M[mi]
    t0, t1 = m["t"]
    b0, b1 = books.get(t0), books.get(t1)
    if b0 is None or b1 is None:
        return None
    sk = fresh([b0, b1], now)
    if sk is None:
        return None
    ev = U.E[m["ei"]]
    found = {}
    fes = [m["fe"], m["fe"]]
    toks = [t0, t1]
    if b0[2] and b1[2] and b0[2][0][0] + b1[2][0][0] < 1.0:
        r = walk([L(b0[2], m["fe"]), L(b1[2], m["fe"])], 1.0)
        d = make_opp("T1A", "locked", ev["cat"], m["q"], toks, [False, False], [b0, b1], fes, r, 1.0, None, "instant_merge")
        if d:
            d["skew"] = sk
            found["T1A|" + t0[-10:] + t1[-10:]] = d
    if b0[3] and b1[3] and b0[3][0][0] + b1[3][0][0] > 1.0:
        r = walk([L(b0[3], m["fe"], True), L(b1[3], m["fe"], True)], -1.0)
        d = make_opp("T1B", "locked", ev["cat"], m["q"], toks, [True, True], [b0, b1], fes, r, -1.0, None, "instant_split_sell")
        if d:
            d["skew"] = sk
            found["T1B|" + t0[-10:] + t1[-10:]] = d
    return found


def eval_t2(sid, now):
    ns = U.negsets.get(sid)
    if ns is None:
        return None
    if not ns["sane"]:
        return {}
    mis = ns["mis"]
    ev = U.E[ns["ei"]]
    ys, nos, bys, bnos = [], [], [], []
    allb = []
    for mi in mis:
        m = U.M[mi]
        by, bn = books.get(m["t"][0]), books.get(m["t"][1])
        if by is None or bn is None:
            return None
        allb += [by, bn]
        bys.append(by)
        bnos.append(bn)
    N = len(mis)
    skY = fresh(bys, now)
    skN = fresh(bnos, now)
    found = {}
    fes = [U.M[mi]["fe"] for mi in mis]
    ytoks = [U.M[mi]["t"][0] for mi in mis]
    ntoks = [U.M[mi]["t"][1] for mi in mis]
    end_ts = max((end_of_market(U.M[mi], ev) or 0) for mi in mis) or ev.get("end")
    xtra = dict(slug=ev["slug"], n=N, outcomes=[U.M[mi]["q"][:50] for mi in mis[:14]], p0sum=round(ns["p0sum"], 3))
    sk = skY
    if skY is not None and all(b[2] for b in bys) and sum(b[2][0][0] for b in bys) < 1.0:
        r = walk([L(b[2], fe) for b, fe in zip(bys, fes)], 1.0)
        d = make_opp("T2A", "locked", ev["cat"], ev["title"], ytoks, [False] * N, bys, fes, r, 1.0, end_ts, "at_resolution", extra=xtra)
        if d:
            d["skew"] = sk
            found["T2A|" + sid] = d
    sk = skN
    if skN is not None and all(b[2] for b in bnos) and sum(b[2][0][0] for b in bnos) < N - 1:
        r = walk([L(b[2], fe) for b, fe in zip(bnos, fes)], float(N - 1))
        d = make_opp("T2B", "locked", ev["cat"], ev["title"], ntoks, [False] * N, bnos, fes, r, float(N - 1), end_ts,
                     "convert_instant_unverified_else_at_resolution", extra=xtra)
        if d:
            d["skew"] = sk
            found["T2B|" + sid] = d
    sk = skY
    if skY is not None and all(b[3] for b in bys) and sum(b[3][0][0] for b in bys) > 1.0:
        r = walk([L(b[3], fe, True) for b, fe in zip(bys, fes)], -1.0)
        d = make_opp("T2C", "locked", ev["cat"], ev["title"], ytoks, [True] * N, bys, fes, r, -1.0, None, "instant_split_convert_sell", extra=xtra)
        if d:
            d["skew"] = sk
            found["T2C|" + sid] = d
    return found


NEAR_STATS = dict(n_eval=0, n_pos=0, best=[], hist=collections.Counter())


def eval_t3(sid, now):
    ax = U.axes.get(sid)
    if ax is None:
        return None
    n = len(ax["thr"])
    tu, td, mis = ax["tu"], ax["td"], ax["mi"]
    bu = [books.get(t) for t in tu]
    bd = [books.get(t) for t in td]
    EMPTY = (-1e12, 0, [], [], 5.0)
    bu = [b if b is not None else EMPTY for b in bu]
    bd = [b if b is not None else EMPTY for b in bd]
    sk = 0.0
    nan = float("nan")
    aU = np.array([b[2][0][0] if b[2] else nan for b in bu])
    aD = np.array([b[2][0][0] if b[2] else nan for b in bd])
    bU = np.array([b[3][0][0] if b[3] else nan for b in bu])
    fe = [U.M[i]["fe"] for i in mis]
    fU = np.array([fee_per_share(a, f) if a == a else nan for a, f in zip(aU, fe)])
    fD = np.array([fee_per_share(a, f) if a == a else nan for a, f in zip(aD, fe)])
    mU = (aU + bU) / 2.0
    thr = ax["thr"]
    m = (aU + fU)[:, None] + (aD + fD)[None, :]
    tU = np.array([b[0] for b in bu])
    tD = np.array([b[0] for b in bd])
    tmax = np.maximum(tU[:, None], tD[None, :])
    tmin = np.minimum(tU[:, None], tD[None, :])
    valid = (thr[:, None] <= thr[None, :]) & ~np.eye(n, dtype=bool) & ~np.isnan(m) & ((tmax - tmin) <= SKEW_MAX)
    midfresh = np.abs(tU[None, :] - tmax) <= SKEW_MAX          # rung-a YES book (only used for P(middle)) must also be recent
    cand = valid & (m < NEAR_MAX_COST + 1e-9)
    if not cand.any():
        return {}
    ev = U.E[U.M[mis[0]]["ei"]]
    P = mU[:, None] - mU[None, :]
    EV = np.where(midfresh, 1.0 + P - m, np.nan)
    # stats of near-middle candidates (cost >= 1)
    nearmask = cand & (m >= 1.0)
    nn = int(nearmask.sum())
    if nn:
        NEAR_STATS["n_eval"] += nn
        evs = EV[nearmask & ~np.isnan(EV)]
        NEAR_STATS["n_pos"] += int((evs > 0).sum())
        if len(evs):
            for e_ in np.clip(np.floor(evs * 100), -20, 20).astype(int):
                NEAR_STATS["hist"][int(e_)] += 1
            mx = float(evs.max())
            if mx > -0.02:
                i_, j_ = np.unravel_index(np.nanargmax(np.where(nearmask, EV, -9)), EV.shape)
                NEAR_STATS["best"].append((round(mx, 4), sid, float(thr[i_]), float(thr[j_]), round(float(m[i_, j_]), 4), round(float(P[i_, j_]), 4), now))
                if len(NEAR_STATS["best"]) > 400:
                    NEAR_STATS["best"] = sorted(NEAR_STATS["best"], reverse=True)[:100]
    found = {}
    ii, jj = np.nonzero(cand)
    for i, j in zip(ii.tolist(), jj.tolist()):
        mm = float(m[i, j])
        legs_b = [bu[i], bd[j]]
        legs_fe = [fe[i], fe[j]]
        toks = [tu[i], td[j]]
        end_ts = max((end_of_market(U.M[mis[i]], ev) or 0), (end_of_market(U.M[mis[j]], ev) or 0)) or None
        extra = dict(thr_b=float(thr[i]), thr_a=float(thr[j]), q_b=U.M[mis[i]]["q"][:60], q_a=U.M[mis[j]]["q"][:60])
        k = "%s|%s|%s" % ("T3", toks[0][-10:], toks[1][-10:])
        if mm < 1.0:
            r = walk([L(bu[i][2], fe[i]), L(bd[j][2], fe[j])], 1.0)
            d = make_opp("T3", "locked", ev["cat"], ev["title"], toks, [False, False], legs_b, legs_fe, r, 1.0, end_ts,
                         "at_resolution_of_later_leg", extra=extra, pmid=None)
            if d:
                d["skew"] = float(abs(tU[i] - tD[j]))
                d["aux"] = [tu[j]]
                found[k + "|L"] = d
        else:
            e = float(EV[i, j])
            if e == e and e > 0:
                # spreads sane? need two-sided books on both rungs
                if not (bu[i][3] and bu[j][3]):
                    continue
                pm = float(P[i, j])
                r = walk([L(bu[i][2], fe[i]), L(bd[j][2], fe[j])], 1.0 + pm, limit=NEAR_MAX_COST)
                d = make_opp("T3", "near", ev["cat"], ev["title"], toks, [False, False], legs_b, legs_fe, r, 1.0 + pm, end_ts,
                             "at_resolution_of_later_leg", extra=extra, ev_ps=e, pmid=pm, m0=mm)
                if d:
                    d["skew"] = float(abs(tU[i] - tD[j]))
                    d["aux"] = [tu[j]]
                    found[k + "|N"] = d
    return found


def evaluate(s, now):
    kind, sid, mi = s
    if kind == "T1":
        found = eval_t1(mi, now)
    elif kind == "T2":
        found = eval_t2(sid, now)
    else:
        found = eval_t3(sid, now)
    if found is None:
        return
    CNT["evals"] += 1
    TR.update((kind, sid), found, now)


def ingest(toks, t_snap, js):
    parsed = []
    got = set()
    for b in js:
        tok = b.get("asset_id")
        if tok is None:
            continue
        ts, asks, bids, ms = parse_book(b)
        parsed.append((tok, ts, asks, bids, ms))
        got.add(tok)
    with LOCK:
        for tok, ts, asks, bids, ms in parsed:
            books[tok] = (t_snap, ts, asks, bids, ms)
        for tok in toks:
            if tok not in got:
                books[tok] = (t_snap, 0, [], [], 5.0)
        aff = {}
        for tok in toks:
            for s in tok_structs.get(tok, ()):
                aff[s[1]] = s
        for s in aff.values():
            try:
                evaluate(s, t_snap)
            except Exception:
                CNT["eval_exc"] += 1
                log("eval exception", s[:2], traceback.format_exc()[-600:])
        CNT["books"] += len(toks)


def screen(s, now):
    kind, sid, mi = s
    if kind == "T1":
        m = U.M[mi]
        a = [sp.get(t) for t in m["t"]]
        if a[0] is None or a[1] is None:
            return
        if (a[0][1] and a[1][1] and a[0][1] + a[1][1] < 1.003) or (a[0][2] and a[1][2] and a[0][2] + a[1][2] > 0.997):
            CNT["screen_T1"] += 1
            promote(m["t"], now)
    elif kind == "T2":
        ns = U.negsets.get(sid)
        if ns is None or not ns["sane"]:
            return
        N = len(ns["mis"])
        ys = [sp.get(U.M[i]["t"][0]) for i in ns["mis"]]
        nos = [sp.get(U.M[i]["t"][1]) for i in ns["mis"]]
        if any(x is None for x in ys) or any(x is None for x in nos):
            return
        if all(x[1] for x in ys) and sum(x[1] for x in ys) < 1.01:
            CNT["screen_T2A"] += 1
            promote([U.M[i]["t"][0] for i in ns["mis"]], now)
        if all(x[1] for x in nos) and sum(x[1] for x in nos) < N - 1 + 0.01:
            CNT["screen_T2B"] += 1
            promote([U.M[i]["t"][1] for i in ns["mis"]], now)
        if all(x[2] for x in ys) and sum(x[2] for x in ys) > 0.99:
            CNT["screen_T2C"] += 1
            promote([U.M[i]["t"][0] for i in ns["mis"]], now)
    else:
        ax = U.axes.get(sid)
        if ax is None:
            return
        nan = float("nan")
        pu = [sp.get(t) for t in ax["tu"]]
        pd = [sp.get(t) for t in ax["td"]]
        aU = np.array([x[1] if x and x[1] else nan for x in pu])
        aD = np.array([x[1] if x and x[1] else nan for x in pd])
        thr = ax["thr"]
        m = aU[:, None] + aD[None, :]
        valid = (thr[:, None] <= thr[None, :]) & ~np.eye(len(thr), dtype=bool) & ~np.isnan(m) & (m < 1.004)
        if valid.any():
            ii, jj = np.nonzero(valid)
            order = np.argsort(m[ii, jj])[:20]
            for k in order:
                i, j = int(ii[k]), int(jj[k])
                CNT["screen_T3"] += 1
                promote([ax["tu"][i], ax["td"][j], ax["tu"][j]], now)


def ingest_prices(toks, t, js):
    with LOCK:
        for tok, d in js.items():
            try:
                bid = float(d.get("BUY") or 0)
                ask = float(d.get("SELL") or 0)
            except Exception:
                continue
            sp[tok] = (t, ask if 0 < ask < 1 else None, bid if bid > 0 else None)
        aff = {}
        for tok in toks:
            for s_ in tok_structs.get(tok, ()):
                aff[s_[1]] = s_
        for s_ in aff.values():
            try:
                screen(s_, t)
            except Exception:
                CNT["screen_exc"] += 1
                log("screen exception", s_[:2], traceback.format_exc()[-600:])
        CNT["pxtoks"] += len(toks)


# ------------------------------------------------------------------ worker threads
def worker(wid):
    while not STOP.is_set():
        pt = take_promo()
        if pt:
            try:
                t_snap, rtt, js = fetch_books(pt)
                if js is not None:
                    ingest(pt, t_snap, js)
                    CNT["promo_books"] += len(pt)
            except Exception:
                CNT["worker_exc"] += 1
                log("promo exc", traceback.format_exc()[-800:])
            continue
        with LOCK:
            b = pick_batch()
        if b is None:
            time.sleep(0.05)
            continue
        try:
            if b["mode"] == "books":
                t_snap, rtt, js = fetch_books(b["toks"])
                if js is not None:
                    ingest(b["toks"], t_snap, js)
            else:
                t_snap, rtt, js = fetch_prices(b["toks"])
                if js is not None:
                    ingest_prices(b["toks"], t_snap, js)
            if js is not None:
                b["last"] = t_snap
                b["rtt"] = rtt
        except Exception:
            CNT["worker_exc"] += 1
            log("worker exc", traceback.format_exc()[-800:])
        finally:
            b["busy"] = False


def leg_state(rec, now):
    d0 = rec["d0"]
    out = []
    for tok, sell, px0 in zip(d0["toks"], d0["sells"], d0["px_first"]):
        b = books.get(tok)
        if b is None:
            out.append([None, None])
            continue
        lv = b[3] if sell else b[2]
        out.append([lv[0][0] if lv else None, b[1]])
    return out


def watcher():
    """fast re-checks of open opportunities: immediate second fetch (>=0.26 s), then 1 s, 2.6 s, 5 s ..."""
    while not STOP.is_set():
        time.sleep(0.05)
        now = time.time()
        with TR.lock:
            due = [r for r in TR.opps.values() if r["next_chk"] <= now]
        TR.flush()
        if not due:
            continue
        due.sort(key=lambda r: (r["variant"] != "locked", r["next_chk"]))
        toks, take = [], []
        for r in due:
            tk = r["d0"]["toks"] + r["d0"].get("aux", [])
            if len(toks) + len(tk) > BATCH:
                break
            toks += tk
            take.append(r)
        toks = list(dict.fromkeys(toks))
        try:
            t_snap, rtt, js = fetch_books(toks)
            if js is None:
                continue
            ingest(toks, t_snap, js)
            with LOCK:
                for r in take:
                    alive = r["key"] in TR.opps and TR.opps[r["key"]]["last"] >= t_snap - 1e-6
                    r["chk"].append([round(t_snap - r["first"], 3), bool(alive), leg_state(r, t_snap), round(rtt, 3)])
                    r["chk_i"] += 1
                    i = r["chk_i"]
                    base = r["first"]
                    if r["variant"] == "locked":
                        nxt = CHK_OFFS[i] if i < len(CHK_OFFS) else CHK_OFFS[-1] + 60.0 * (i - len(CHK_OFFS) + 1)
                    else:
                        nxt = max(CHK_OFFS[min(i + 1, len(CHK_OFFS) - 1)], 5.0) * 1.0 + 20.0 * i
                    r["next_chk"] = max(base + nxt, time.time() + 0.2) if alive else 1e18
                    if len(r["chk"]) > 60:
                        r["chk"] = r["chk"][:12] + r["chk"][-40:]
            CNT["rechecks"] += len(take)
        except Exception:
            CNT["watch_exc"] += 1
            log("watcher exc", traceback.format_exc()[-800:])


# ------------------------------------------------------------------ housekeeping
def du(path):
    tot = 0
    for dp, dn, fn in os.walk(path):
        for f in fn:
            try:
                tot += os.path.getsize(os.path.join(dp, f))
            except Exception:
                pass
    return tot


def snapshot(full):
    os.makedirs(SNAPDIR, exist_ok=True)
    t = time.gmtime()
    name = os.path.join(SNAPDIR, ("full_" if full else "hot_") + time.strftime("%Y%m%d_%H%M", t) + ".jsonl.gz")
    n = 0
    with LOCK:
        hot_toks = set()
        for b in batches:
            if b["tier"] in ("hot", "near") and b["mode"] == "books":
                hot_toks.update(b["toks"])
        for r in TR.opps.values():
            hot_toks.update(r["d0"]["toks"])
        rows = []
        if full:
            for tk, v in sp.items():
                rows.append([tk[-12:], v[2], None, v[1], None, int(v[0] * 1000)])
            hot_toks = set()
        for tk in hot_toks:
            b = books.get(tk)
            if not b or not (b[2] or b[3]):
                continue
            rows.append([tk[-12:], b[3][0][0] if b[3] else None, b[3][0][1] if b[3] else None, b[2][0][0] if b[2] else None,
                         b[2][0][1] if b[2] else None, b[1]])
    with gzip.open(name, "wt") as f:
        f.write(json.dumps(dict(t=time.time(), full=full)) + "\n")
        for r in rows:
            f.write(json.dumps(r, separators=(",", ":")) + "\n")
            n += 1
    return n


def status_loop():
    t_start = time.time()
    last_snap_hot = 0
    last_snap_full = 0
    last_ck = 0
    prev = collections.Counter()
    prev_t = time.time()
    while not STOP.is_set():
        time.sleep(10)
        now = time.time()
        try:
            TR.flush()
            if now - last_ck > 60:
                TR.checkpoint()
                last_ck = now
            free = shutil.disk_usage(DATA).free / 1e9
            size_mb = du(DATA) / 1e6 if int(now) % 60 < 10 else getattr(status_loop, "size_mb", 0)
            status_loop.size_mb = size_mb
            if size_mb < DATA_CAP_MB * 0.9:
                if now - last_snap_hot > 900:
                    snapshot(False)
                    last_snap_hot = now
                if now - last_snap_full > 3600:
                    snapshot(True)
                    last_snap_full = now
            with LOCK:
                tiers = collections.Counter()
                for b in batches:
                    tiers[b["tier"] + "_" + b["mode"]] += len(b["toks"])
                # sweep age per tier
                ages = {}
                for tier in ("hot", "near", "warm"):
                    ls = [now - b["last"] for b in batches if b["tier"] == tier and b["last"] > 0]
                    ages[tier] = dict(max=round(max(ls), 1) if ls else None, mean=round(sum(ls) / len(ls), 1) if ls else None,
                                      unfetched=sum(1 for b in batches if b["tier"] == tier and b["last"] == 0))
                if not sweep_done["boot"] and all(b["last"] > 0 for b in batches):
                    sweep_done["boot"] = True
                if sweep_done["boot"] and now - last_repack > 600:
                    repack()
                openc = collections.Counter(r["typ"] + "_" + r["variant"] for r in TR.opps.values())
            dt_ = now - prev_t
            rate = {k: round((CNT[k] - prev[k]) / dt_, 2) for k in ("req", "preq", "books", "pxtoks", "evals", "rechecks", "promo_books")}
            prev = collections.Counter(CNT)
            prev_t = now
            st = dict(t=now, utc=time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime(now)), uptime_h=round((now - t_start) / 3600, 3),
                      universe_age_min=round((now - U.built) / 60, 1), tokens=len(books), tiers=dict(tiers), sweep_ages=ages,
                      boot_done=sweep_done["boot"], counters=dict(CNT), rate_per_s=rate, open_opps=dict(openc),
                      opened_total=dict((k, v) for k, v in TR.ctr.items()), free_gb=round(free, 2), data_mb=round(size_mb, 1),
                      near_stats=dict(n_eval=NEAR_STATS["n_eval"], n_pos=NEAR_STATS["n_pos"]),
                      limiter_penalty=bool(time.time() < max(LIM.penalty_until, LIMP.penalty_until)), sp_tokens=len(sp), promo_q=len(PROMO_Q))
            tmp = STATUS + ".tmp"
            with open(tmp, "w") as f:
                json.dump(st, f)
            os.replace(tmp, STATUS)
            with open(os.path.join(DATA, "near_stats.json"), "w") as f:
                json.dump(dict(n_eval=NEAR_STATS["n_eval"], n_pos=NEAR_STATS["n_pos"], hist=dict(NEAR_STATS["hist"]),
                               best=sorted(NEAR_STATS["best"], reverse=True)[:50]), f)
            if free < FREE_STOP_GB:
                log("DISK LOW: free %.2f GB < %.1f -> stopping" % (free, FREE_STOP_GB))
                st["stopped"] = "disk_free"
                json.dump(st, open(STATUS, "w"))
                open(os.path.join(DATA, "STOPPED_DISK"), "w").write(str(free))
                TR.flush(force=True)
                os._exit(3)
            if size_mb > DATA_CAP_MB:
                log("DATA CAP exceeded %.0f MB -> stopping" % size_mb)
                open(os.path.join(DATA, "STOPPED_DATACAP"), "w").write(str(size_mb))
                TR.flush(force=True)
                os._exit(4)
        except Exception:
            log("status exc", traceback.format_exc()[-800:])


def universe_loop():
    while not STOP.is_set():
        age = time.time() - U.built
        if age >= UNIVERSE_EVERY:
            tmp = UPKL + ".new"
            t0 = time.time()
            try:
                subprocess.run(["nice", "-n", "10", sys.executable, os.path.join(SRC, "universe.py"), "build", tmp], check=True,
                               stdout=open(os.path.join(DATA, "universe_build.log"), "a"), stderr=subprocess.STDOUT, timeout=900)
                os.replace(tmp, UPKL)
                swap_universe(UPKL)
                with LOCK:
                    valid = {(k, sid) for lst in tok_structs.values() for (k, sid, _) in lst}
                    TR.close_struct_gone(valid)
                log("universe refreshed in %.0fs" % (time.time() - t0))
            except Exception:
                log("universe refresh failed", traceback.format_exc()[-500:])
                U.built = time.time() - UNIVERSE_EVERY + 120      # retry in 2 min
        time.sleep(15)


def recover_checkpoint():
    if not os.path.exists(CKPT):
        return
    try:
        snap = json.load(open(CKPT))
    except Exception:
        return
    for r in snap:
        TR.w(dict(ev="close", key=r["key"], variant=r["variant"], typ=r["typ"], cat=r["cat"], title=r["title"], first=r["first"],
                  last=r["last"], vanish_obs=None, start_est=r["start_est"], n_obs=r["n_obs"], reason="restart", nlegs=r["nlegs"],
                  first_obs=r["d0"], max_obs=r["dmax"], chk=r["chk"], leg_px_first=r["leg_px_first"], leg_ts_first=r["leg_ts_first"],
                  end_ts=r.get("end_ts"), realize=None, skew=None, fee_desc=None, extra=None))
    log("recovered %d open opps from checkpoint as truncated closes" % len(snap))
    os.remove(CKPT)


def main():
    global TR
    os.makedirs(DATA, exist_ok=True)
    TR = Tracker()
    recover_checkpoint()
    log("scanner starting; rate=%s workers=%s" % (RATE, WORKERS))
    if not os.path.exists(UPKL) or time.time() - os.path.getmtime(UPKL) > UNIVERSE_EVERY:
        log("building universe (subprocess) ...")
        subprocess.run([sys.executable, os.path.join(SRC, "universe.py"), "build", UPKL], check=True,
                       stdout=open(os.path.join(DATA, "universe_build.log"), "a"), stderr=subprocess.STDOUT)
    swap_universe(UPKL)
    U.built = os.path.getmtime(UPKL)
    threads = [threading.Thread(target=worker, args=(i,), daemon=True) for i in range(WORKERS)]
    threads += [threading.Thread(target=watcher, daemon=True), threading.Thread(target=status_loop, daemon=True),
                threading.Thread(target=universe_loop, daemon=True)]
    for t in threads:
        t.start()
    while True:
        time.sleep(5)
        dead = [t for t in threads if not t.is_alive()]
        if dead:
            log("thread died -> exit for supervisor restart")
            TR.flush(force=True)
            sys.exit(1)


if __name__ == "__main__":
    main()
