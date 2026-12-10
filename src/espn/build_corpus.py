#!/usr/bin/env python3
"""Build games / plays / player_box parquet from fetch shards.

Output (all under /home/user/nbadata/espn/corpus):
  games.parquet, player_box.parquet, plays/season=YYYY/part.parquet
Derived play fields: clock_s, game_sec_elapsed, secs_left_reg, secs_left_ot, secs_left_game,
flags, possession state after the play (poss_home in {+1,-1,0}), ft_owed_home (signed), etc.
"""
import os, glob, json, re
import numpy as np, pandas as pd

ROOT = "/home/user/nbadata/espn"; SH = f"{ROOT}/shards"; OUT = f"{ROOT}/corpus"
os.makedirs(OUT + "/plays", exist_ok=True)
STYPE = {2: "REG", 3: "POST", 5: "PLAYIN"}


def load(name):
    fs = sorted(glob.glob(f"{SH}/{name}_*.parquet"))
    return pd.concat([pd.read_parquet(f) for f in fs], ignore_index=True)


def is_turnover(t):
    t = t.lower()
    return ("turnover" in t) or t in ("traveling", "offensive charge", "double dribble", "discontinue dribble",
                                      "backcourt", "lane violation", "three-second violation", "5-second violation")


def possession(g, plays, home_id, away_id, ath_team):
    """Return arrays poss_home(+1/-1/0), poss_pending(bool), ft_owed_home(signed int) after each play."""
    n = len(plays)
    ph = np.zeros(n, np.int8); pend = np.zeros(n, bool); fto = np.zeros(n, np.int8)
    tid = plays.team_id.values; tt = plays.type_text.values; sc = plays.scoring_play.values
    shoot = plays.shooting_play.values; txt = plays.text.values; a3 = plays.a3.values
    per = plays.period.values
    poss = 0; pending = False; owed_team = 0; owed = 0; last_per = 0

    def side(t):  # +1 home, -1 away, 0 unknown
        if t == home_id: return 1
        if t == away_id: return -1
        return 0
    for i in range(n):
        T = tt[i]; s = side(tid[i]) if tid[i] is not None and tid[i] == tid[i] else 0
        if per[i] != last_per:
            last_per = per[i]
            poss = 0; pending = False
        if T.startswith("Free Throw"):
            m = re.search(r"(\d) of (\d)", T)
            if m:
                k, nn = int(m.group(1)), int(m.group(2))
                owed = nn - k; owed_team = s if owed > 0 else 0
                if owed == 0:
                    if sc[i]: poss = -s; pending = False
                    else: poss = -s; pending = True   # missed last FT: rebound decides
                else:
                    poss = -s; pending = False
            else:  # technical FT
                pass
        elif T in ("Offensive Rebound", "Defensive Rebound"):
            if s: poss = s; pending = False
        elif T == "Shooting Foul":
            if s:
                owed_team = -s; owed = 2; poss = s; pending = False
        elif T in ("Jump Ball", "Jumpball"):
            a = a3[i]
            if a is not None and a == a and a in ath_team: poss = side(ath_team[a]); pending = False
        elif is_turnover(T):
            if s: poss = -s; pending = False
        elif T in ("Personal Foul", "Loose Ball Foul", "Personal Take Foul", "Transition Take Foul", "Offensive Foul"):
            if s: poss = -s; pending = False
        elif sc[i] and s:  # made field goal (or goaltending)
            poss = -s; pending = False; owed = 0 if owed_team != -s else owed
        elif shoot[i] and not sc[i] and s:  # missed FG: tentative defensive rebound
            poss = -s; pending = True
        ph[i] = poss; pend[i] = pending; fto[i] = owed_team * owed if owed else 0
    return ph, pend, fto


def main():
    sb = {}
    for l in open(f"{ROOT}/index/scoreboard.jsonl"):
        r = json.loads(l); sb[r["espn_id"]] = r
    g = load("games").drop_duplicates("espn_id")
    g = g[g.stype.isin(STYPE) & g.h_id.astype(int).le(30) & g.a_id.astype(int).le(30)].copy()
    p = load("plays").drop_duplicates(["espn_id", "ord"])
    b = load("box").drop_duplicates(["espn_id", "athlete_id"])
    p = p[p.espn_id.isin(g.espn_id)]; b = b[b.espn_id.isin(g.espn_id)]
    print("games", len(g), "plays", len(p), "box", len(b))
    # ---- plays derived
    p = p.sort_values(["espn_id", "ord"], kind="stable").reset_index(drop=True)
    p["seq"] = p.groupby("espn_id").cumcount().astype(np.int32)
    p = p.rename(columns={"seq": "espn_seq_unused"}) if False else p
    per = p.period.values; cs = p.clock_s.values
    reg = per <= 4
    elapsed = np.where(reg, (per - 1) * 720 + (720 - cs), 2880 + (per - 5) * 300 + (300 - cs))
    p["game_sec_elapsed"] = elapsed.astype(np.float32)
    p["secs_left_reg"] = np.where(reg, np.maximum(0, 2880 - elapsed), 0).astype(np.float32)
    p["secs_left_ot"] = np.where(reg, 0, cs).astype(np.float32)
    # seconds left in the current "segment of the game": regulation -> 2880-elapsed ; OT -> clock in that OT
    p["secs_left_game"] = np.where(reg, np.maximum(0, 2880 - elapsed), cs).astype(np.float32)
    _ts = pd.to_datetime(p.wallclock, utc=True, errors="coerce")
    p["wallclock_ts"] = ((_ts - pd.Timestamp("1970-01-01", tz="UTC")).dt.total_seconds()).round().astype("Int64")  # epoch seconds UTC
    # ESPN's running score is sometimes stale (lagging) on plays right after a basket; true score is monotone
    # non-decreasing, so repair with a per-game running max (raw kept as *_raw).
    p["home_score_raw"] = p.home_score; p["away_score_raw"] = p.away_score
    p["home_score"] = p.groupby("espn_id").home_score.cummax(); p["away_score"] = p.groupby("espn_id").away_score.cummax()
    p["score_repaired"] = (p.home_score != p.home_score_raw) | (p.away_score != p.away_score_raw)
    tt = p.type_text
    p["is_ft"] = tt.str.startswith("Free Throw")
    p["is_shot"] = p.shooting_play & ~p.is_ft
    p["is_fg_made"] = p.scoring_play & ~p.is_ft
    p["is_ft_made"] = p.scoring_play & p.is_ft
    p["is_three"] = p.is_shot & (p.pts_att == 3)
    p["is_turnover"] = tt.map(is_turnover)
    p["is_oreb"] = tt.eq("Offensive Rebound"); p["is_dreb"] = tt.eq("Defensive Rebound")
    p["is_foul"] = tt.str.contains("Foul") & ~p.is_ft
    p["is_sub"] = tt.eq("Substitution"); p["is_timeout"] = tt.str.contains("Timeout")
    p["margin"] = (p.home_score - p.away_score).astype(np.int16)
    # possession per game
    gi = g.set_index("espn_id")
    atm = b.groupby("espn_id").apply(lambda d: dict(zip(d.athlete_id, d.team_id)), include_groups=False).to_dict()
    ph = np.zeros(len(p), np.int8); pend = np.zeros(len(p), bool); fto = np.zeros(len(p), np.int8)
    starts = p.groupby("espn_id").indices
    for eid, idx in starts.items():
        sub = p.iloc[idx]
        a, c, d = possession(eid, sub, gi.at[eid, "h_id"], gi.at[eid, "a_id"], atm.get(eid, {}))
        ph[idx] = a; pend[idx] = c; fto[idx] = d
    p["poss_home"] = ph; p["poss_pending"] = pend; p["ft_owed_home"] = fto
    # ---- games table
    agg = p.groupby("espn_id").agg(tip_wallclock=("wallclock_ts", "min"), n_periods=("period", "max"),
                                   n_plays=("seq", "size"), wc_frac=("wallclock_ts", lambda s: s.notna().mean()),
                                   last_home=("home_score", "last"), last_away=("away_score", "last"),
                                   n_score_repaired=("score_repaired", "sum"))
    g = g.merge(agg.drop(columns="n_plays"), left_on="espn_id", right_index=True, how="left")
    g["n_plays"] = g.n_plays.fillna(0).astype(int)
    g["season"] = g.season_year.astype(int)
    g["season_label"] = (g.season - 1).astype(str) + "-" + (g.season % 100).astype(str).str.zfill(2)
    g["season_type"] = g.stype.map(STYPE)
    g["date_utc"] = pd.to_datetime(g.date, utc=True)
    g["h_score"] = pd.to_numeric(g.h_score, errors="coerce"); g["a_score"] = pd.to_numeric(g.a_score, errors="coerce")
    g["wallclock_available"] = g.wallclock_flag & (g.wc_frac.fillna(0) > 0.9)
    g["pbp_complete"] = (g.last_home == g.h_score) & (g.last_away == g.a_score) & (g.n_plays >= 300)
    g["home_win"] = (g.h_score > g.a_score).astype("float").where(g.h_score.notna())
    gcols = ["espn_id", "season", "season_label", "season_type", "date_utc", "tip_wallclock", "h_abbr", "h_id",
             "a_abbr", "a_id", "h_score", "a_score", "home_win", "n_periods", "n_plays", "wallclock_available",
             "wc_frac", "neutral", "last_home", "last_away", "pbp_complete", "n_score_repaired", "pc_provider", "pc_spread", "pc_ou", "pc_h_ml", "pc_a_ml"]
    g = g[gcols].sort_values(["date_utc", "espn_id"]).reset_index(drop=True)
    g.to_parquet(f"{OUT}/games.parquet", compression="zstd", index=False)
    # ---- plays by season
    p = p.merge(g[["espn_id", "season"]], on="espn_id")
    pcols = ["espn_id", "seq", "period", "clock_s", "game_sec_elapsed", "secs_left_reg", "secs_left_ot", "secs_left_game",
             "home_score", "away_score", "home_score_raw", "away_score_raw", "margin", "scoring_play", "score_value", "team_id", "type_id", "type_text", "text",
             "wallclock_ts", "is_shot", "is_three", "is_ft", "is_fg_made", "is_ft_made", "is_turnover", "is_oreb", "is_dreb",
             "is_foul", "is_sub", "is_timeout", "poss_home", "poss_pending", "ft_owed_home", "a1", "a2", "a3", "espn_wp", "season"]
    for s, d in p[pcols].groupby("season"):
        os.makedirs(f"{OUT}/plays/season={s}", exist_ok=True)
        d.drop(columns="season").to_parquet(f"{OUT}/plays/season={s}/part.parquet", compression="zstd", index=False)
    b = b.merge(g[["espn_id", "season"]], on="espn_id")
    b.to_parquet(f"{OUT}/player_box.parquet", compression="zstd", index=False)
    print("done")


if __name__ == "__main__":
    main()
