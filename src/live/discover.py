#!/usr/bin/env python3
"""Find tonight's NBA games + all six-type Polymarket markets (Gamma), ESPN ids, pregame p0/pre_total (causal Elo).
Writes DATA/tonight.json.  Usage: discover.py [YYYY-MM-DD slug date]"""
import sys, re, json, requests, numpy as np, pandas as pd
from cl import *
import pregame

DATE = sys.argv[1] if len(sys.argv) > 1 else "2026-12-10"
H = dict(UA); H["Accept-Encoding"] = "gzip"


def gamma_events():
    out = []; cur = None
    for _ in range(40):
        p = dict(tag_id=745, closed="false", limit=100, order="startDate", ascending="true")
        if cur: p["after_cursor"] = cur
        j = requests.get(f"{GAMMA}/events/keyset", params=p, headers=H, timeout=60).json()
        for e in j["events"]:
            if re.match(rf"^nba-[a-z0-9]+-[a-z0-9]+-{DATE}$", e["slug"]): out.append(e)
        cur = j.get("next_cursor")
        if not cur or not j["events"]: break
    return out


def pregame_for(games):
    """games: list of dict(espn_id,h_id,a_id,date_utc).  Causal Elo p0 / pre_total using pregame.py's code + saved params."""
    P = json.load(open(f"{ROOT}/results/espn/pregame_params.json"))
    g = pd.read_parquet(f"{DATA.replace('live','espn')}/corpus/games.parquet")
    g = g[["espn_id", "season", "date_utc", "h_id", "a_id", "h_score", "a_score", "neutral"]].copy()
    new = pd.DataFrame([dict(espn_id=x["espn_id"], season=int(g.season.max()), date_utc=pd.Timestamp(x["date_utc"]), h_id=x["h_id"], a_id=x["a_id"],
                             h_score=np.nan, a_score=np.nan, neutral=False) for x in games])
    g = pd.concat([g, new], ignore_index=True).sort_values(["date_utc", "espn_id"]).reset_index(drop=True)
    g["neutral"] = g.neutral.fillna(False)
    eh, ea = run_elo_(g, P)
    d = eh - ea
    g["p0"] = 1 / (1 + np.exp(-(P["logit_a"] + P["logit_b"] * d / 100.0)))
    tot = (g.h_score + g.a_score).values
    alpha = 1 - 0.5 ** (1 / P["total_halflife"])
    team = {}; lg_sum = 0.0; lg_n = 0; prev = None; raw = np.zeros(len(g))
    for i in range(len(g)):
        s = g.season.values[i]
        if s != prev:
            prev = s
            for k in team: team[k] = 0.5 * team[k] + 0.5 * (lg_sum / lg_n if lg_n else 220.0)
        lg = lg_sum / lg_n if lg_n else 220.0
        raw[i] = 0.5 * (team.get(g.h_id.values[i], lg) + team.get(g.a_id.values[i], lg))
        if np.isfinite(tot[i]):
            for t in (g.h_id.values[i], g.a_id.values[i]):
                team[t] = team.get(t, lg) + alpha * (tot[i] - team.get(t, lg))
            lg_sum += tot[i]; lg_n += 1
    g["pre_total"] = P["total_coef"][0] + P["total_coef"][1] * raw
    return g.set_index("espn_id")


def run_elo_(g, P):
    return pregame.run_elo(g, P["K"], P["hca"], P["carry"])


def main():
    sb = requests.get("https://site.api.espn.com/apis/site/v2/sports/basketball/nba/scoreboard?dates=" + DATE.replace("-", ""), headers=UA, timeout=30).json()
    espn = {}
    for e in sb["events"]:
        c = e["competitions"][0]; comp = {x["homeAway"]: x for x in c["competitors"]}
        espn[(comp["away"]["team"]["abbreviation"], comp["home"]["team"]["abbreviation"])] = dict(
            espn_id=e["id"], date_utc=e["date"], h_id=comp["home"]["team"]["id"], a_id=comp["away"]["team"]["id"], h_abbr=comp["home"]["team"]["abbreviation"],
            a_abbr=comp["away"]["team"]["abbreviation"])
    evs = gamma_events()
    games = []
    for e in evs:
        m = re.match(r"^nba-([a-z0-9]+)-([a-z0-9]+)-", e["slug"]); a, h = m.group(1), m.group(2)
        key = (POLY2ESPN.get(a, a.upper()), POLY2ESPN.get(h, h.upper()))
        ei = espn.get(key)
        if not ei: print("NO ESPN MATCH", e["slug"], key); continue
        teams = {t["ordering"]: t for t in e["teams"]}
        away_t, home_t = teams["away"], teams["home"]
        n2a = {}
        for t in e["teams"]:
            for k in (t.get("name"), t.get("alias")):
                if k: n2a[k.lower()] = t["abbreviation"].lower()
        mk = []
        for mm in e["markets"]:
            typ = MKT_TYPES.get(mm.get("sportsMarketType"))
            if not typ: continue
            oc = json.loads(mm["outcomes"]); tk = json.loads(mm["clobTokenIds"])
            line = None; yes_team = None
            if typ.endswith("spread"):
                r = re.search(r"\(([+-]?\d+(?:\.\d+)?)\)\s*$", mm["question"]); line = float(r.group(1)) if r else None
                yes_team = n2a.get(oc[0].lower())
            elif typ.endswith("moneyline"): yes_team = n2a.get(oc[0].lower())
            elif typ.endswith("total"): line = mm.get("line")
            fs = mm.get("feeSchedule") or {}
            mk.append(dict(market_id=int(mm["id"]), market_type=typ, line=line, yes_team=yes_team, yes_token=tk[0], no_token=tk[1],
                           yes_outcome=oc[0], no_outcome=oc[1], question=mm["question"], slug=mm["slug"], condition_id=mm.get("conditionId"),
                           fee_rate=fs.get("rate") or 0.0, fee_exp=fs.get("exponent") or 1, tick=mm.get("orderPriceMinTickSize") or 0.01,
                           min_size=mm.get("orderMinSize"), accepting=mm.get("acceptingOrders")))
        games.append(dict(slug=e["slug"], event_id=e["id"], poly_game_id=e.get("gameId"), start=e["startTime"], away=a, home=h,
                          away_name=away_t["name"], home_name=home_t["name"], markets=mk, **ei))
    try:
        pg = pregame_for([{k: gm[k] for k in ("espn_id", "h_id", "a_id", "date_utc")} for gm in games])
        for gm in games:
            gm["p0"] = float(pg.at[gm["espn_id"], "p0"]); gm["pre_total"] = float(pg.at[gm["espn_id"], "pre_total"]); gm["pregame_src"] = "elo"
    except Exception as ex:
        print("no corpus -> ESPN pickcenter pregame lines", repr(ex)[:80])
        from scipy.stats import norm
        for gm in games:
            gm["p0"], gm["pre_total"], gm["pregame_src"] = 0.5, 226.0, "default"
            try:
                j = requests.get("https://site.api.espn.com/apis/site/v2/sports/basketball/nba/summary?event=" + gm["espn_id"], headers=UA, timeout=30).json()
                pc = (j.get("pickcenter") or [{}])[0]
                if pc.get("overUnder"): gm["pre_total"] = float(pc["overUnder"])
                hm = (pc.get("homeTeamOdds") or {}).get("moneyLine"); am = (pc.get("awayTeamOdds") or {}).get("moneyLine")
                def imp(x): return 100 / (x + 100) if x > 0 else -x / (-x + 100)
                if hm is not None and am is not None: gm["p0"] = imp(hm) / (imp(hm) + imp(am)); gm["pregame_src"] = "espn_pickcenter"
                elif pc.get("spread") is not None:  # spread = home line (negative if home favoured)
                    gm["p0"] = float(norm.cdf(-float(pc["spread"]) / 12.0)); gm["pregame_src"] = "espn_spread"
            except Exception as e2: print("pickcenter fail", gm["slug"], e2)
        gm["n_markets"] = len(gm["markets"])
    for gm in games: gm["n_markets"] = len(gm["markets"])
    games.sort(key=lambda x: x["start"])
    json.dump(games, open(f"{DATA}/tonight.json", "w"))
    for gm in games:
        print(gm["slug"], gm["espn_id"], gm["start"], gm["n_markets"], "p0=%.3f pre_total=%.1f" % (gm["p0"], gm["pre_total"]))
    print("tokens", sum(2 * g["n_markets"] for g in games))


if __name__ == "__main__":
    main()
