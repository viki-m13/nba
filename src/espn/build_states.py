#!/usr/bin/env python3
"""Per-play game states (after each play) joined with pregame features and final outcomes.
Output: corpus/states.parquet (only pbp_complete games; trivial end-of-game rows dropped)."""
import glob
import numpy as np, pandas as pd

ROOT = "/home/user/nbadata/espn/corpus"
FOUL_T = {"Personal Foul", "Shooting Foul", "Loose Ball Foul", "Personal Take Foul", "Transition Take Foul",
          "Flagrant Foul Type 1", "Flagrant Foul Type 2", "Away from Play Foul", "Clear Path Foul", "Inbound Foul"}


def main():
    g = pd.read_parquet(f"{ROOT}/games.parquet")
    pg = pd.read_parquet(f"{ROOT}/pregame.parquet")
    g = g.merge(pg, on="espn_id")
    g = g[g.pbp_complete].copy()
    g["final_margin"] = (g.h_score - g.a_score).astype(np.int16)
    g["final_total"] = (g.h_score + g.a_score).astype(np.int16)
    cols = ["espn_id", "seq", "period", "clock_s", "game_sec_elapsed", "secs_left_game", "home_score", "away_score",
            "margin", "team_id", "type_text", "poss_home", "poss_pending", "ft_owed_home", "wallclock_ts", "espn_wp",
            "is_ft", "is_shot", "is_three", "is_fg_made", "is_ft_made", "is_turnover"]
    out = []
    for f in sorted(glob.glob(f"{ROOT}/plays/season=*/part.parquet")):
        s = int(f.split("season=")[1].split("/")[0])
        p = pd.read_parquet(f, columns=cols)
        p = p[p.espn_id.isin(g.espn_id)]
        p["season"] = s
        out.append(p)
    p = pd.concat(out, ignore_index=True).sort_values(["espn_id", "seq"]).reset_index(drop=True)
    p = p.merge(g[["espn_id", "h_id", "a_id", "home_win", "final_margin", "final_total", "p0", "pre_margin", "pre_total",
                   "season_type", "n_periods"]], on="espn_id")
    # period team fouls (fouling team = team_id of foul play)
    isf = p.type_text.isin(FOUL_T)
    hf = (isf & (p.team_id == p.h_id)).astype(np.int8); af = (isf & (p.team_id == p.a_id)).astype(np.int8)
    key = [p.espn_id, p.period]
    p["home_pf"] = hf.groupby(key).cumsum().astype(np.int8); p["away_pf"] = af.groupby(key).cumsum().astype(np.int8)
    p["ot"] = p.period > 4
    p["t"] = p.secs_left_game
    p["cur_total"] = (p.home_score + p.away_score).astype(np.int16)
    # drop trivial rows: End Game, and end-of-period (reg or OT) rows whose outcome is already fixed
    triv = p.type_text.eq("End Game") | ((p.clock_s == 0) & (p.period >= 4) & (p.margin != 0) & (p.period == p.n_periods))
    p = p[~triv].copy()
    # outcome-dependent rows in the middle (margin at OT end) keep. Compact dtypes.
    for c in ["t", "clock_s", "game_sec_elapsed", "p0", "pre_margin", "pre_total"]:
        p[c] = p[c].astype(np.float32)
    p["y"] = p.home_win.astype(np.int8)
    keep = ["espn_id", "season", "season_type", "seq", "period", "ot", "t", "game_sec_elapsed", "home_score", "away_score",
            "margin", "cur_total", "poss_home", "poss_pending", "ft_owed_home", "home_pf", "away_pf", "p0", "pre_margin",
            "pre_total", "y", "final_margin", "final_total", "n_periods", "wallclock_ts", "espn_wp", "type_text", "team_id",
            "is_ft", "is_shot", "is_three", "is_fg_made", "is_ft_made", "is_turnover"]
    p[keep].to_parquet(f"{ROOT}/states.parquet", compression="zstd", index=False)
    print(len(p), p.espn_id.nunique())


if __name__ == "__main__":
    main()
