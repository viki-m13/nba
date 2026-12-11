#!/usr/bin/env python3
"""Universe builder for the PAPER-ONLY Polymarket locked-profit scanner.

Streams Gamma /events/keyset (all active, non-closed events), slims every market to the few fields we
need, and derives the *structures* that can carry locked profit:
  - negsets : verified-exhaustive negRisk events (non-augmented)         -> type 2
  - axes    : ladders of monotone threshold markets (sports + text)      -> type 3
  - every binary market is implicitly a type-1 structure.
Writes an atomic pickle (universe.pkl).  NEVER touches wallets / keys / orders.

CLI:  python3 universe.py build <out.pkl>
"""
import sys, os, re, json, time, pickle, hashlib, datetime as dt
import requests

UA = "research-client/1.0"
GAMMA = "https://gamma-api.polymarket.com"
MARGIN_SPORTS = {"nba", "wnba", "cbb", "ncaab", "nfl", "cfb", "nhl", "mlb"}
CHUNK_MAX = 450

MONTHS = {m: i + 1 for i, m in enumerate(
    ["january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november", "december"])}
for k, v in list(MONTHS.items()):
    MONTHS[k[:3]] = v
MON_RE = r"(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)"
DATE_RE = re.compile(r"\b(" + MON_RE + r")\.?\s+(\d{1,2})(?:st|nd|rd|th)?(?:,?\s+(20\d\d))?\b", re.I)
NUM_RE = re.compile(r"(?<![\w.])\$?\d[\d,]*(?:\.\d+)?\s?(?:[kKmMbB]\b|%|\s?(?:million|billion|thousand)\b)?")

UP_WORDS = ["above", "over", "greater than", "at least", "more than", "exceed", "higher than", "or more", "or higher", "surpass", "(high)"]
DOWN_WORDS = ["below", "under", "less than", "fewer than", "lower than", "at most", "or less", "or fewer", "or lower", "dip to", "fall to", "drop to", "(low)"]


def categorize(tags, sport):
    slugs = {t.get("slug") for t in (tags or [])}
    if sport:
        return "sports:" + sport
    for k, c in [("crypto", "crypto"), ("politics", "politics"), ("elections", "politics"), ("geopolitics", "geopolitics"),
                 ("economy", "economy"), ("fed", "economy"), ("finance", "finance"), ("stocks", "finance"), ("tech", "tech"),
                 ("weather", "weather"), ("culture", "culture"), ("pop-culture", "culture"), ("sports", "sports:other"),
                 ("esports", "sports:esports"), ("mentions", "mentions")]:
        if k in slugs:
            return c
    return "other"


def parse_ts(s):
    if not s:
        return None
    try:
        s = str(s).replace(" ", "T")
        if s.endswith("+00"):
            s += ":00"
        if s.endswith("Z"):
            s = s[:-1] + "+00:00"
        d = dt.datetime.fromisoformat(s)
        if d.tzinfo is None:
            d = d.replace(tzinfo=dt.timezone.utc)
        return d.timestamp()
    except Exception:
        return None


def mask_desc(s):
    s = (s or "")
    s = DATE_RE.sub("<D>", s)
    s = NUM_RE.sub("<N>", s)
    return hashlib.md5(re.sub(r"\s+", " ", s).strip().lower().encode()).hexdigest()[:12]


def fee_tuple(m):
    en = m.get("feesEnabled")
    fs = m.get("feeSchedule") or {}
    if en is None and not fs:
        # field absent: unknown -> conservative default (Other/General 0.05)
        return (1, 0.05, 1.0, 1)
    if not en:
        return (0, 0.0, 1.0, 0)
    try:
        return (1, float(fs.get("rate", 0.05)), float(fs.get("exponent", 1)), 0)
    except Exception:
        return (1, 0.05, 1.0, 1)


def slim_market(m):
    try:
        toks = json.loads(m.get("clobTokenIds") or "[]")
        outs = json.loads(m.get("outcomes") or "[]")
        prices = json.loads(m.get("outcomePrices") or "[]")
    except Exception:
        return None
    if len(toks) != 2 or len(outs) != 2:
        return None
    if not (m.get("enableOrderBook") and m.get("acceptingOrders", True) and not m.get("closed") and m.get("active", True)):
        return None
    try:
        p0 = float(prices[0])
    except Exception:
        p0 = None
    return dict(c=m.get("conditionId"), t=toks, o=outs, q=(m.get("question") or "")[:140], slug=m.get("slug"),
                ms=float(m.get("orderMinSize") or 5), tick=float(m.get("orderPriceMinTickSize") or 0.01),
                fe=fee_tuple(m), p0=p0, typ=m.get("sportsMarketType"), line=m.get("line"),
                end=parse_ts(m.get("endDate")), gst=parse_ts(m.get("gameStartTime")),
                src=(m.get("resolutionSource") or ""), dm=mask_desc(m.get("description")),
                neg=bool(m.get("negRisk")), nego=bool(m.get("negRiskOther")),
                fb=m.get("fallbackResolutionType"), vol=float(m.get("volume24hr") or 0))


def slim_event(e):
    sp = (e.get("sport") or {}).get("sport") if isinstance(e.get("sport"), dict) else None
    ms = []
    for m in e.get("markets", []):
        sm = slim_market(m)
        if sm:
            ms.append(sm)
    if not ms:
        return None
    return dict(id=e.get("id"), slug=e.get("slug"), title=(e.get("title") or "")[:120], neg=bool(e.get("negRisk")), nraw=len(e.get("markets", [])),
                aug=bool(e.get("negRiskAugmented")), cat=categorize(e.get("tags"), sp), sport=sp,
                game=e.get("gameId"), start=parse_ts(e.get("startTime")), end=parse_ts(e.get("endDate")),
                teams=[t.get("name") for t in (e.get("teams") or [])], markets=ms)


def fetch_all(sess=None, log=print):
    s = sess or requests.Session()
    s.headers["User-Agent"] = UA
    cur = None
    evs = []
    pages = 0
    while True:
        p = dict(active="true", closed="false", limit=100)
        if cur:
            p["after_cursor"] = cur
        for attempt in range(6):
            r = s.get(GAMMA + "/events/keyset", params=p, timeout=90)
            if r.status_code == 429:
                time.sleep(2 ** attempt)
                continue
            r.raise_for_status()
            break
        d = r.json()
        pages += 1
        for e in d.get("events", []):
            se = slim_event(e)
            if se:
                evs.append(se)
        cur = d.get("next_cursor")
        if not cur or not d.get("events"):
            break
        time.sleep(0.15)
    log(f"gamma: {pages} pages, {len(evs)} events with orderbook markets")
    return evs


# ---------------------------------------------------------------- ladders (type 3)
def half_line(x):
    try:
        x = float(x)
    except Exception:
        return None
    return x if abs((x * 2) % 2 - 1) < 1e-9 else None


def sports_axes(ev):
    """Return list of axes for one sports game event. Each axis: dict(key, items=[(thr,tokU,tokD,mi)], note)."""
    if ev["sport"] not in MARGIN_SPORTS and ev["sport"] is None:
        return []
    axes = {}
    teams = ev["teams"]
    R = teams[0] if len(teams) == 2 else None
    O = teams[1] if len(teams) == 2 else None
    for mi, m in enumerate(ev["markets"]):
        typ, line = m["typ"], m["line"]
        o = m["o"]
        if typ is None:
            continue
        # totals-style (Over/Under)
        if o == ["Over", "Under"] and typ.endswith("totals") and line is not None:
            L = half_line(line)
            if L is None:
                continue
            key = (typ, re.sub(r"\d+(?:\.\d+)?", "#", m["q"]))
            axes.setdefault(key, []).append((L, m["t"][0], m["t"][1], mi))
        elif o == ["Yes", "No"] and line is not None and "O/U" in m["q"] and typ in (
                "points", "rebounds", "assists", "threes", "steals", "blocks"):
            L = half_line(line)
            if L is None:
                continue
            key = (typ, re.sub(r"\d+(?:\.\d+)?", "#", m["q"]))
            axes.setdefault(key, []).append((L, m["t"][0], m["t"][1], mi))
        elif ev["sport"] in MARGIN_SPORTS and R and typ in ("spreads", "first_half_spreads", "q1_spreads", "q2_spreads", "q3_spreads", "q4_spreads") and line is not None:
            L = half_line(line)
            mm = re.match(r"^(?:\w+ )?(?:\dH |\dQ )?Spread: (.+) \(([+-]?\d+(?:\.\d+)?)\)$", m["q"])
            if L is None or not mm:
                continue
            T = mm.group(1)
            if o[0] != T or set(o) != {R, O}:
                continue
            # token0 = T covers line L : margin_T + L > 0
            if T == R:
                it = (-L, m["t"][0], m["t"][1], mi)       # m_R > -L  (U=tok0, D=tok1)
            else:
                it = (L, m["t"][1], m["t"][0], mi)        # m_R > L is tok1 ; m_R < L is tok0
            axes.setdefault((typ, "margin"), []).append(it)
        elif ev["sport"] in MARGIN_SPORTS and R and typ == "moneyline" and set(o) == {R, O}:
            if o[0] == R:
                it = (0.0, m["t"][0], m["t"][1], mi)
            else:
                it = (0.0, m["t"][1], m["t"][0], mi)
            axes.setdefault(("spreads", "margin"), []).append(it)   # ML joins the full-game margin axis
    out = []
    for key, items in axes.items():
        if len(items) >= 2:
            out.append(dict(key="S|%s|%s|%s" % (ev["slug"], key[0], key[1][:40]), items=sorted(items), kind="sports"))
    return out


def tokens_of(q):
    """numeric / date tokens of a question, as (kind, text, value, span)"""
    toks = []
    used = []
    for m in DATE_RE.finditer(q):
        mon = MONTHS.get(m.group(1).lower()[:3])
        day = int(m.group(2))
        yr = int(m.group(3)) if m.group(3) else 0
        toks.append(("d", m.group(0), (yr, mon, day), m.span()))
        used.append(m.span())
    for m in NUM_RE.finditer(q):
        sp = m.span()
        if any(a <= sp[0] < b for a, b in used):
            continue
        txt = m.group(0)
        t = txt.strip().lower().replace("$", "").replace(",", "")
        mult = 1.0
        for suf, mu in (("million", 1e6), ("billion", 1e9), ("thousand", 1e3), ("k", 1e3), ("m", 1e6), ("b", 1e9)):
            if t.endswith(suf):
                mult = mu
                t = t[: -len(suf)].strip()
                break
        t = t.replace("%", "")
        try:
            v = float(t) * mult
        except Exception:
            continue
        toks.append(("n", txt, v, sp))
    toks.sort(key=lambda x: x[3][0])
    return toks


def dir_match(w, mq, p):
    """direction word must sit immediately next to the VARYING placeholder at index p of the masked question:
    prefix words ('above @', 'dip to @') or suffix qualifiers ('@ (high)', '@ or higher')."""
    before, after = mq[:p], mq[p + 1:]
    if w.startswith("(") or w.startswith("or "):
        return re.match(r"\s*" + re.escape(w), after) is not None
    return re.search(r"(?<!\w)" + re.escape(w) + r"\s*(?:to\s+)?$", before) is not None


def mq_pos_v(mq, vi):
    return [i for i, ch in enumerate(mq) if ch == "@"][vi]


def text_axes(ev):
    """Generic one-varying-token ladders inside a non-game event. Strict: identical masked question, same
    description mask, same resolution source, same endDate for numeric ladders."""
    cand = {}
    for mi, m in enumerate(ev["markets"]):
        if m["o"] != ["Yes", "No"]:
            continue
        q = m["q"]
        toks = tokens_of(q)
        if not toks or len(toks) > 6:
            continue
        masked = q
        for k, txt, v, sp in sorted(toks, key=lambda x: -x[3][0]):
            masked = masked[: sp[0]] + "@" + masked[sp[1]:]
        if re.search(r"[-−]\s*@", masked):
            continue
        key = (masked, m["src"], m["dm"], len(toks))
        cand.setdefault(key, []).append((mi, toks))
    out = []
    for key, lst in cand.items():
        if len(lst) < 2:
            continue
        n = len(lst[0][1])
        varying = [i for i in range(n) if len({(t[i][0], t[i][2]) for _, t in lst}) > 1]
        if len(varying) != 1:
            continue
        vi = varying[0]
        kinds = {t[vi][0] for _, t in lst}
        if len(kinds) != 1:
            continue
        kind = kinds.pop()
        mq = key[0].lower()
        pos = [i for i, ch in enumerate(mq) if ch == "@"]
        if len(pos) != n or "@" in ev["markets"][lst[0][0]]["q"]:
            continue
        pv = pos[vi]
        up = [w for w in UP_WORDS if dir_match(w, mq, pv)]
        dn = [w for w in DOWN_WORDS if dir_match(w, mq, pv)]
        if kind == "d":
            if not re.search(r"(?<!\w)(by|before)\s*$", mq[:mq_pos_v(mq, vi)]):
                continue
            direction = "D"          # Yes = T <= date  => lower thr (earlier) implies higher thr
        else:
            if bool(up) == bool(dn):
                continue
            direction = "U" if up else "D"
        ends = {ev["markets"][mi]["end"] for mi, _ in lst}
        if kind == "n" and len(ends) > 1:
            continue
        items = []
        seen = set()
        for mi, t in lst:
            m = ev["markets"][mi]
            val = t[vi][2]
            if kind == "d":
                yr, mon, day = val
                if not yr:
                    ey = dt.datetime.fromtimestamp((m["end"] or time.time()) - 2 * 86400, dt.timezone.utc).year
                    yr = ey
                val = yr * 10000 + mon * 100 + day
            if val in seen:
                items = None
                break
            seen.add(val)
            if direction == "U":
                items.append((float(val), m["t"][0], m["t"][1], mi))     # Yes = V > thr
            else:
                items.append((float(val), m["t"][1], m["t"][0], mi))     # Yes = V < thr  => U token is the No
        if not items or len(items) < 2:
            continue
        if kind == "d":
            # parsed deadline order must agree with endDate order (guards missing-year / mislabelled dates)
            ends_by_val = [ev["markets"][x[3]]["end"] or 0 for x in sorted(items)]
            if any(b < a for a, b in zip(ends_by_val, ends_by_val[1:])):
                continue
        out.append(dict(key="X|%s|%s|%s" % (ev["slug"], direction, key[0][:50]), items=sorted(items), kind="text_" + kind))
    return out


def build(log=print):
    evs = fetch_all(log=log)
    M = []           # flat list of markets
    E = []
    axes = []
    negsets = []
    chunks = []
    for ev in evs:
        ei = len(E)
        mis = []
        for m in ev["markets"]:
            m["ei"] = ei
            mis.append(len(M))
            M.append(m)
        local_to_global = dict(enumerate(mis))
        evi = dict(slug=ev["slug"], title=ev["title"], cat=ev["cat"], sport=ev["sport"], start=ev["start"], end=ev["end"],
                   game=ev["game"], neg=ev["neg"], aug=ev["aug"], mis=mis)
        E.append(evi)
        fams = []     # lists of global market idx forming a family (kept together in batches)
        # negsets: verified-exhaustive = negRisk, non-augmented, >=2 open markets, and event lists all its markets open
        if ev["neg"] and not ev["aug"] and len(ev["markets"]) >= 2 and ev["nraw"] == len(ev["markets"]) and all(m["neg"] for m in ev["markets"]):
            negsets.append(dict(ei=ei, mis=mis, n=len(mis)))
            fams.append(mis)
        # ladders
        axs = []
        if ev["game"] is not None or ev["sport"]:
            axs = sports_axes(ev)
        else:
            axs = text_axes(ev)
        for a in axs:
            a["items"] = [(thr, tu, td, local_to_global[mi]) for thr, tu, td, mi in a["items"]]
            a["ei"] = ei
            axes.append(a)
            fams.append(sorted({x[3] for x in a["items"]}))
        # tokens grouped into chunks: families first, then leftover markets
        placed = set()
        units = []
        for f in fams:
            f2 = [g for g in f if g not in placed]
            if f2:
                placed.update(f2)
                units.append(f2)
        rest = [g for g in mis if g not in placed]
        if rest:
            units.append(rest)
        for u in units:
            # split big units on market boundaries
            cur = []
            for g in u:
                if len(cur) * 2 + 2 > CHUNK_MAX:
                    chunks.append(dict(ei=ei, mis=cur))
                    cur = []
                cur.append(g)
            if cur:
                chunks.append(dict(ei=ei, mis=cur))
    # merge small chunks of the same event greedily (consecutive) up to CHUNK_MAX tokens
    merged = []
    for c in chunks:
        if merged and merged[-1]["ei"] == c["ei"] and (len(merged[-1]["mis"]) + len(c["mis"])) * 2 <= CHUNK_MAX:
            merged[-1]["mis"] = merged[-1]["mis"] + c["mis"]
        else:
            merged.append(dict(ei=c["ei"], mis=list(c["mis"])))
    # merge small chunks across events (same hotness decided later in scanner) just by adjacency up to CHUNK_MAX
    uni = dict(built=time.time(), M=M, E=E, axes=axes, negsets=negsets, chunks=merged)
    log(f"universe: events={len(E)} markets={len(M)} axes={len(axes)} negsets={len(negsets)} chunks={len(merged)}")
    return uni


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "build":
        out = sys.argv[2]
        uni = build()
        tmp = out + ".tmp"
        with open(tmp, "wb") as f:
            pickle.dump(uni, f, protocol=4)
        os.replace(tmp, out)
        print("wrote", out, os.path.getsize(out) // 1024, "KB")
