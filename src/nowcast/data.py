"""Data access for the nowcast study (paper/research only).  Caches parsed tob arrays under /home/user/nbadata/nowcast."""
import os, sys, json, glob, gzip, pickle, numpy as np, pandas as pd
sys.path[:0] = ["/home/user/nba/src/live", "/home/user/nba/src/espn", "/home/user/nba/src/strat"]
DATA = "/home/user/nbadata/live"; CACHE = "/home/user/nbadata/nowcast"; RES = "/home/user/nba/results/nowcast"
GAMES = json.load(open(f"{DATA}/tonight.json"))
TOKENS = json.load(open(f"{DATA}/tokens.json")); TI = {t: i for i, t in enumerate(TOKENS)}
RESOL = {int(k): float(v["yes_final"]) for k, v in json.load(open(f"{DATA}/resolution.json"))["markets"].items() if v["yes_final"] is not None}
# tip-off order (by scheduled start, ties by list order): first six = DEV, last seven = HOLD
ORDER = sorted(range(len(GAMES)), key=lambda i: (GAMES[i]["start"], i))
DEV = [GAMES[i]["slug"] for i in ORDER[:6]]; HOLD = [GAMES[i]["slug"] for i in ORDER[6:]]
GBY = {g["slug"]: g for g in GAMES}

def load_tob():
    p = f"{CACHE}/tob.pkl"
    if os.path.exists(p): return pickle.load(open(p, "rb"))
    parts = []
    for f in sorted(glob.glob(f"{DATA}/tob/tob_*.jsonl.gz")):
        parts.append(pd.read_csv(f, header=None, names=["t", "idx", "bid", "bsz", "ask", "asz"], compression="gzip", on_bad_lines="skip", dtype=str))
    d = pd.concat(parts, ignore_index=True)
    for c in d.columns: d[c] = pd.to_numeric(d[c], errors="coerce")
    d = d[d.t.notna() & d.idx.notna()].copy(); d["idx"] = d.idx.astype(int); d["t"] = d.t.astype("int64")
    d = d.sort_values(["idx", "t"], kind="stable")
    out = {int(i): dict(t=g.t.values, bid=g.bid.values, bsz=g.bsz.fillna(0).values, ask=g.ask.values, asz=g.asz.fillna(0).values) for i, g in d.groupby("idx")}
    pickle.dump(out, open(p, "wb"), protocol=4); return out

def read_jl(stream):
    out = []
    for fn in sorted(glob.glob(f"{DATA}/{stream}/{stream}_*.jsonl.gz")):
        with gzip.open(fn, "rt") as f:
            for l in f:
                if not l.strip(): continue
                if "\t" in l[:20]:
                    a, b = l.split("\t", 1)
                    try: x = json.loads(b); x["recv"] = int(a); out.append(x)
                    except Exception: pass
                else:
                    try: out.append(json.loads(l))
                    except Exception: pass
    return out

def restart_ms():
    import time, calendar
    out = []
    for l in open(f"{DATA}/monitor.log"):
        if "recorder started" in l: out.append(calendar.timegm(time.strptime("2026-12-11 " + l[:8], "%Y-%m-%d %H:%M:%S")) * 1000)
    return out
