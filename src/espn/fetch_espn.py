#!/usr/bin/env python3
"""ESPN NBA corpus fetcher (resumable, <=4 concurrent, parse-and-discard raw JSON).

Stage 1: scoreboard per date -> index/scoreboard.jsonl (+ dates_done.txt)
Stage 2: summary per event  -> shards/{games,plays,box}_NNNNN.parquet (zstd)

Usage: nohup python3 fetch_espn.py > fetch.log 2>&1 &
"""
import json, os, sys, time, threading, datetime as dt, random
from concurrent.futures import ThreadPoolExecutor, as_completed
import requests
import pandas as pd

ROOT = "/home/user/nbadata/espn"
IDX = f"{ROOT}/index"; SH = f"{ROOT}/shards"
os.makedirs(IDX, exist_ok=True); os.makedirs(SH, exist_ok=True)
UA = {"User-Agent": "research-client/1.0"}
SB = "https://site.api.espn.com/apis/site/v2/sports/basketball/nba/scoreboard?dates="
SM = "https://site.api.espn.com/apis/site/v2/sports/basketball/nba/summary?event="
RANGES = [(dt.date(2019, 10, 1), dt.date(2026, 7, 5)), (dt.date(2026, 10, 1), dt.date(2026, 12, 8))]
KEEP_TYPES = {2, 3, 5}  # regular, post, play-in (type 1 preseason dropped)
NW = 4
_tl = threading.local()


def sess():
    if not hasattr(_tl, "s"):
        _tl.s = requests.Session(); _tl.s.headers.update(UA)
    return _tl.s


def get(url, tries=6):
    for i in range(tries):
        try:
            r = sess().get(url, timeout=45)
            if r.status_code == 200:
                return r.json()
            if r.status_code in (400, 404):
                return None
            time.sleep(min(60, 2 ** i + random.random()))
        except Exception:
            time.sleep(min(60, 2 ** i + random.random()))
    raise RuntimeError("fetch failed " + url)


def daterange():
    for a, b in RANGES:
        d = a
        while d <= b:
            yield d; d += dt.timedelta(days=1)


def stage1():
    done_f = f"{IDX}/dates_done.txt"
    done = set(open(done_f).read().split()) if os.path.exists(done_f) else set()
    todo = [d.strftime("%Y%m%d") for d in daterange() if d.strftime("%Y%m%d") not in done]
    # always refetch the last 3 dates of the 2026-27 range (games may have just finished)
    print(f"stage1: {len(todo)} dates", flush=True)
    out = open(f"{IDX}/scoreboard.jsonl", "a"); dd = open(done_f, "a")

    def one(ds):
        j = get(SB + ds)
        rows = []
        for e in (j or {}).get("events", []):
          try:
            c = e["competitions"][0]
            comp = {x["homeAway"]: x for x in c["competitors"]}
            rows.append(dict(espn_id=e["id"], date=e["date"], sb_date=ds, season_year=e["season"]["year"],
                             stype=e["season"]["type"], status=e["status"]["type"]["name"],
                             h_abbr=comp["home"]["team"]["abbreviation"], h_id=comp["home"]["team"]["id"],
                             a_abbr=comp["away"]["team"]["abbreviation"], a_id=comp["away"]["team"]["id"],
                             h_score=comp["home"].get("score"), a_score=comp["away"].get("score"),
                             name=e.get("name"), nper=e["status"].get("period")))
          except Exception:
            continue  # e.g. non-NBA preseason opponent without abbreviation
        return ds, rows

    with ThreadPoolExecutor(NW) as ex:
        for k, f in enumerate(as_completed([ex.submit(one, d) for d in todo])):
            ds, rows = f.result()
            for r in rows: out.write(json.dumps(r) + "\n")
            dd.write(ds + "\n")
            if k % 100 == 0:
                out.flush(); dd.flush(); print("sb", k, ds, flush=True)
    out.close(); dd.close()


def clock_s(v):
    try:
        if ":" in v:
            m, s = v.split(":"); return int(m) * 60 + float(s)
        return float(v)
    except Exception:
        return None


def parse(eid, j):
    hdr = j["header"]; comp = hdr["competitions"][0]
    cc = {x["homeAway"]: x for x in comp["competitors"]}
    plays = j.get("plays") or []
    wp = {w["playId"]: w["homeWinPercentage"] for w in (j.get("winprobability") or [])}
    prow = []
    for i, p in enumerate(plays):
        pa = [x["athlete"]["id"] for x in p.get("participants", []) if "athlete" in x]
        prow.append(dict(espn_id=eid, ord=i, seq=int(p["sequenceNumber"]), period=p["period"]["number"],
                         clock_s=clock_s(p["clock"]["displayValue"]), home_score=p.get("homeScore"),
                         away_score=p.get("awayScore"), scoring_play=bool(p.get("scoringPlay")),
                         score_value=p.get("scoreValue", 0), team_id=(p.get("team") or {}).get("id"),
                         type_id=p["type"].get("id"), type_text=p["type"].get("text"), text=p.get("text"),
                         wallclock=p.get("wallclock"), shooting_play=bool(p.get("shootingPlay")),
                         pts_att=p.get("pointsAttempted"),
                         a1=pa[0] if len(pa) > 0 else None, a2=pa[1] if len(pa) > 1 else None,
                         a3=pa[2] if len(pa) > 2 else None, espn_wp=wp.get(p["id"])))
    pc = (j.get("pickcenter") or [{}])
    pc0 = pc[0] if pc else {}
    g = dict(espn_id=eid, season_year=hdr["season"]["year"], stype=hdr["season"]["type"],
             date=comp["date"], status=comp["status"]["type"]["name"],
             wallclock_flag=bool(j.get("wallclockAvailable")),
             h_abbr=cc["home"]["team"]["abbreviation"], h_id=cc["home"]["team"]["id"],
             a_abbr=cc["away"]["team"]["abbreviation"], a_id=cc["away"]["team"]["id"],
             h_score=cc["home"].get("score"), a_score=cc["away"].get("score"),
             neutral=comp.get("neutralSite"), n_plays=len(plays),
             pc_provider=(pc0.get("provider") or {}).get("name"), pc_spread=pc0.get("spread"),
             pc_ou=pc0.get("overUnder"), pc_h_ml=(pc0.get("homeTeamOdds") or {}).get("moneyLine"),
             pc_a_ml=(pc0.get("awayTeamOdds") or {}).get("moneyLine"),
             pc_h_fav=(pc0.get("homeTeamOdds") or {}).get("favorite"))
    brow = []
    for t in (j.get("boxscore") or {}).get("players", []):
        tid = t["team"]["id"]; tab = t["team"].get("abbreviation")
        for st in t.get("statistics", [])[:1]:
            keys = st["keys"]
            for a in st["athletes"]:
                m = dict(zip(keys, a.get("stats", [])))
                def iv(k):
                    try: return int(m.get(k))
                    except Exception: return None
                try: mins = float(m.get("minutes"))
                except Exception: mins = None
                fg = (m.get("fieldGoalsMade-fieldGoalsAttempted") or "").split("-")
                brow.append(dict(espn_id=eid, athlete_id=a["athlete"]["id"], name=a["athlete"].get("displayName"),
                                 team_id=tid, team=tab, minutes=mins, pts=iv("points"), reb=iv("rebounds"),
                                 ast=iv("assists"), oreb=iv("offensiveRebounds"), dreb=iv("defensiveRebounds"),
                                 stl=iv("steals"), blk=iv("blocks"), tov=iv("turnovers"), pf=iv("fouls"),
                                 starter=bool(a.get("starter")), dnp=bool(a.get("didNotPlay")),
                                 fgm=int(fg[0]) if len(fg) == 2 and fg[0].isdigit() else None,
                                 fga=int(fg[1]) if len(fg) == 2 and fg[1].isdigit() else None))
    return g, prow, brow


def flush(buf, n):
    g, p, b = buf
    for name, rows in (("games", g), ("plays", p), ("box", b)):
        pd.DataFrame(rows).to_parquet(f"{SH}/{name}_{n:05d}.parquet", compression="zstd", index=False)


def stage2():
    ev = {}
    for l in open(f"{IDX}/scoreboard.jsonl"):
        r = json.loads(l)
        if r["stype"] in KEEP_TYPES and r["status"] == "STATUS_FINAL":
            ev[r["espn_id"]] = r
    # drop all-star / non-NBA team events: NBA team ids are 1..30
    ev = {k: v for k, v in ev.items() if v["h_id"].isdigit() and v["a_id"].isdigit() and int(v["h_id"]) <= 30 and int(v["a_id"]) <= 30}
    done = set()
    for f in os.listdir(SH):
        if f.startswith("games_"):
            done |= set(pd.read_parquet(f"{SH}/{f}", columns=["espn_id"]).espn_id)
    nxt = 1 + max([int(f[6:11]) for f in os.listdir(SH) if f.startswith("games_")] or [-1])
    failed = open(f"{IDX}/failed.txt", "a")
    todo = [k for k in ev if k not in done]
    print(f"stage2: {len(ev)} games, {len(done)} done, {len(todo)} todo", flush=True)
    buf = ([], [], []); cnt = 0; t0 = time.time()

    def one(eid):
        j = get(SM + eid)
        if j is None: return eid, None
        return eid, parse(eid, j)

    with ThreadPoolExecutor(NW) as ex:
        for k, f in enumerate(as_completed([ex.submit(one, e) for e in todo])):
            try:
                eid, res = f.result()
            except Exception as e:
                failed.write(f"err {e}\n"); failed.flush(); continue
            if res is None:
                failed.write(eid + "\n"); failed.flush(); continue
            buf[0].append(res[0]); buf[1].extend(res[1]); buf[2].extend(res[2]); cnt += 1
            if cnt >= 250:
                flush(buf, nxt); nxt += 1; buf = ([], [], []); cnt = 0
            if k % 100 == 0:
                print(f"s2 {k}/{len(todo)} {time.time()-t0:.0f}s", flush=True)
    if cnt: flush(buf, nxt)
    print("stage2 done", flush=True)


if __name__ == "__main__":
    if "--skip1" not in sys.argv: stage1()
    stage2()
    print("ALL DONE", flush=True)
