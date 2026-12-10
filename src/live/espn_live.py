"""Live ESPN summary -> per-play state frame identical (by construction) to build_corpus/build_states derivations."""
import numpy as np, pandas as pd, requests, time, threading
from cl import *
import fetch_espn as FE
import build_corpus as BC
from states import FOUL_T

SM = "https://site.api.espn.com/apis/site/v2/sports/basketball/nba/summary?event="
_tl = threading.local()


def fetch_summary(eid):
    if not hasattr(_tl, "s"):
        _tl.s = requests.Session(); _tl.s.headers.update(UA)
    t_req = now_ms()
    r = _tl.s.get(SM + str(eid), timeout=15)
    t_rcv = now_ms()
    r.raise_for_status()
    hd = {k: r.headers.get(k) for k in ("date", "age", "cache-control", "etag", "last-modified")}
    return r.json(), t_req, t_rcv, hd


def status_of(j):
    st = j["header"]["competitions"][0]["status"]["type"]
    return st.get("name"), st.get("state"), bool(st.get("completed"))


def build_S(j, game):
    """State frame (one row per play, state AFTER the play)."""
    g, prow, brow = FE.parse(str(game["espn_id"]), j)
    if not prow: return None
    p = pd.DataFrame(prow)
    atm = {b["athlete_id"]: b["team_id"] for b in brow}
    p = p.sort_values("ord", kind="stable").reset_index(drop=True)
    p["seq_"] = np.arange(len(p), dtype=np.int32)
    per = p.period.values; cs = p.clock_s.astype(float).values
    reg = per <= 4
    el = np.where(reg, (per - 1) * 720 + (720 - cs), 2880 + (per - 5) * 300 + (300 - cs))
    p["game_sec_elapsed"] = el
    p["secs_left_game"] = np.where(reg, np.maximum(0, 2880 - el), cs)
    ts = pd.to_datetime(p.wallclock, utc=True, errors="coerce")
    p["wallclock_ms"] = (ts - pd.Timestamp("1970-01-01", tz="UTC")).dt.total_seconds() * 1000.0
    p["wallclock_ms"] = p.wallclock_ms.cummax()
    p["home_score"] = p.home_score.astype(float).cummax(); p["away_score"] = p.away_score.astype(float).cummax()
    p["margin"] = (p.home_score - p.away_score)
    p["cur_total"] = p.home_score + p.away_score
    h_id, a_id = str(game["h_id"]), str(game["a_id"])
    ph, pend, fto = BC.possession(None, p, h_id, a_id, atm)
    p["poss_home"] = ph; p["poss_pending"] = pend; p["ft_owed"] = fto
    isf = p.type_text.isin(FOUL_T)
    hf = (isf & (p.team_id == h_id)).astype(np.int8); af = (isf & (p.team_id == a_id)).astype(np.int8)
    key = [p.period]
    p["home_pf"] = hf.groupby(key).cumsum().astype(np.int8); p["away_pf"] = af.groupby(key).cumsum().astype(np.int8)
    p["t"] = p.secs_left_game
    p["espn_id"] = str(game["espn_id"])
    p["p0"] = game["p0"]; p["pre_total"] = game["pre_total"]
    e = p.game_sec_elapsed.values.astype(float); c = p.cur_total.values.astype(float)
    jj = np.clip(np.searchsorted(e, e - 360.0, side="left") - 1, 0, None)
    base = np.where(e - 360.0 <= 0, 0.0, c[jj])
    p["rec_pts"] = c - base; p["rec_secs"] = np.minimum(e, 360.0)
    name, state, done = status_of(j)
    p["is_last"] = False
    if done: p.loc[p.index[-1], "is_last"] = True
    h1 = p[p.period == 2]
    if len(h1) and ((p.period >= 3).any() or done):
        h1l = h1.iloc[-1]; p["h1_margin"] = h1l.margin; p["h1_total"] = h1l.cur_total
    else:
        p["h1_margin"] = np.nan; p["h1_total"] = np.nan
    lastp2 = (p.period == 2) & (~(p.period.shift(-1) == 2))
    p["h1_done"] = (p.period >= 3) | lastp2 & ((p.period.shift(-1) > 2) | done | (p.clock_s <= 0))
    # 1H is only "done" if the period-2 clock hit 0 or period 3 started
    p["h1_done"] = (p.period >= 3) | ((p.period == 2) & (p.clock_s <= 0))
    p["h1_margin"] = p.h1_margin.where(p.h1_done); p["h1_total"] = p.h1_total.where(p.h1_done)
    p["game_status"] = name
    return p
