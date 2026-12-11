#!/usr/bin/env python3
"""Rebuild the ESPN corpus the totals study needs.
Stage 1: scoreboard for every date 2019-10-01..2026-12-12 (scores + neutral flag, used ONLY to roll the causal Elo/EWMA pregame features forward from 2019-20).
Stage 2: full play-by-play summaries only for games dated >= 2025-10-01 (2025-26 and 2026-27). The total model (<= 2024-25 fit) is NOT refit,
so earlier play-by-play is not needed.  Reuses parse()/get() from src/espn/fetch_espn.py.  Resumable.  NW workers (default 2)."""
import sys, os, json, time, datetime as dt
sys.path.insert(0, "/home/user/nba/src/espn")
import fetch_espn as F
from concurrent.futures import ThreadPoolExecutor, as_completed
import pandas as pd
NW = int(sys.argv[1]) if len(sys.argv) > 1 else 2
END = dt.date.fromisoformat(sys.argv[2]) if len(sys.argv) > 2 else dt.date(2026, 12, 12)
IDX, SH = F.IDX, F.SH
PBP_FROM = "2025-10-01"


def stage1():
    done_f = f"{IDX}/dates_done.txt"
    done = set(open(done_f).read().split()) if os.path.exists(done_f) else set()
    ds_all = []
    d = dt.date(2019, 10, 1)
    while d <= END:
        if not (dt.date(2026, 7, 6) <= d < dt.date(2026, 10, 1)): ds_all.append(d.strftime("%Y%m%d"))
        d += dt.timedelta(days=1)
    recent = set(ds_all[-5:])                      # always refresh the last few days (games may just have finished)
    todo = [x for x in ds_all if x not in done or x in recent]
    print("stage1", len(todo), flush=True)
    out = open(f"{IDX}/scoreboard.jsonl", "a"); dd = open(done_f, "a")

    def one(ds):
        j = F.get(F.SB + ds); rows = []
        for e in (j or {}).get("events", []):
            try:
                c = e["competitions"][0]; comp = {x["homeAway"]: x for x in c["competitors"]}
                rows.append(dict(espn_id=e["id"], date=e["date"], sb_date=ds, season_year=e["season"]["year"], stype=e["season"]["type"],
                                 status=e["status"]["type"]["name"], h_abbr=comp["home"]["team"]["abbreviation"], h_id=comp["home"]["team"]["id"],
                                 a_abbr=comp["away"]["team"]["abbreviation"], a_id=comp["away"]["team"]["id"], h_score=comp["home"].get("score"),
                                 a_score=comp["away"].get("score"), name=e.get("name"), nper=e["status"].get("period"), neutral=c.get("neutralSite")))
            except Exception:
                continue
        return ds, rows
    with ThreadPoolExecutor(NW) as ex:
        for k, f in enumerate(as_completed([ex.submit(one, x) for x in todo])):
            ds, rows = f.result()
            for r in rows: out.write(json.dumps(r) + "\n")
            dd.write(ds + "\n")
            if k % 100 == 0: out.flush(); dd.flush(); print("sb", k, ds, flush=True)
    out.close(); dd.close()


def stage2():
    ev = {}
    for l in open(f"{IDX}/scoreboard.jsonl"):
        r = json.loads(l)
        if r["stype"] in F.KEEP_TYPES and r["status"] == "STATUS_FINAL" and r["date"][:10] >= PBP_FROM:
            ev[r["espn_id"]] = r
    ev = {k: v for k, v in ev.items() if v["h_id"].isdigit() and v["a_id"].isdigit() and int(v["h_id"]) <= 30 and int(v["a_id"]) <= 30}
    done = set()
    for f in os.listdir(SH):
        if f.startswith("games_"): done |= set(pd.read_parquet(f"{SH}/{f}", columns=["espn_id"]).espn_id)
    nxt = 1 + max([int(f[6:11]) for f in os.listdir(SH) if f.startswith("games_")] or [-1])
    failed = open(f"{IDX}/failed.txt", "a")
    todo = [k for k in ev if k not in done]
    print(f"stage2: {len(ev)} games, {len(done)} done, {len(todo)} todo", flush=True)
    buf = ([], [], []); cnt = 0; t0 = time.time()

    def one(eid):
        j = F.get(F.SM + eid)
        return eid, (None if j is None else F.parse(eid, j))
    with ThreadPoolExecutor(NW) as ex:
        for k, f in enumerate(as_completed([ex.submit(one, e) for e in todo])):
            try: eid, res = f.result()
            except Exception as e: failed.write(f"err {e}\n"); failed.flush(); continue
            if res is None: failed.write(eid + "\n"); failed.flush(); continue
            buf[0].append(res[0]); buf[1].extend(res[1]); buf[2].extend(res[2]); cnt += 1
            if cnt >= 250: F.flush(buf, nxt); nxt += 1; buf = ([], [], []); cnt = 0
            if k % 100 == 0: print(f"s2 {k}/{len(todo)} {time.time()-t0:.0f}s", flush=True)
    if cnt: F.flush(buf, nxt)
    print("stage2 done", flush=True)


if __name__ == "__main__":
    stage1(); stage2(); print("ALL DONE", flush=True)
