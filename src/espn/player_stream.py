#!/usr/bin/env python3
"""Per-play cumulative player stats (pts/reb/ast) + on-court minutes from the play stream; reconcile vs boxscore.

Outputs (corpus/):
  player_recon.parquet     per (game, player): stream final pts/reb/ast/minutes vs box
  player_snaps.parquet     snapshots on a game-time grid: cur stats, mins so far, on_court, margin, secs left, target (box final)
Snapshots exist only for players with a box line (minutes>0) in games with pbp_complete.
"""
import glob, re, sys
import numpy as np, pandas as pd

ROOT = "/home/user/nbadata/espn/corpus"
GRID = np.arange(0, 2880, 120.0)  # elapsed seconds at which we snapshot (regulation only)


def run_game(p, box, h_id):
    """p: plays for one game (sorted); box: players with team. Returns recon rows + snapshots."""
    pl = {}  # athlete -> dict
    for r in box.itertuples():
        pl[r.athlete_id] = dict(team=r.team_id, start=bool(r.starter), pts=0, reb=0, ast=0, on=bool(r.starter), since=0.0,
                                mins=0.0, box_min=r.minutes, b_pts=r.pts, b_reb=r.reb, b_ast=r.ast, name=r.name)
    el = p.game_sec_elapsed.values; per = p.period.values; a1 = p.a1.values; a2 = p.a2.values
    sv = p.score_value.values; sc = p.scoring_play.values; tt = p.type_text.values; txt = p.text.values
    isft = p.is_ft.values; marg = p.margin.values; sl = p.secs_left_game.values
    snaps = []; gi = 0; n = len(p)
    ngrid = len(GRID)

    def snap_at(tau, i_prev):
        # state after play index i_prev (last play with elapsed <= tau)
        m = marg[i_prev]
        for a, d in pl.items():
            mins = d["mins"] + ((tau - d["since"]) if d["on"] else 0.0)
            if d["on"] or mins > 0 or d["start"]:
                snaps.append((a, d["team"], tau, d["pts"], d["reb"], d["ast"], mins / 60.0, d["on"], d["start"], m,
                              2880.0 - tau))
    for i in range(n):
        # emit snapshots for grid times strictly before this play's elapsed (state is state after previous play)
        while gi < ngrid and GRID[gi] <= el[i] and i > 0:
            snap_at(GRID[gi], i - 1); gi += 1
        T = tt[i]
        if T == "Substitution":
            if a1[i] in pl and a2[i] in pl:
                e, l = pl[a1[i]], pl[a2[i]]
                if l["on"]: l["mins"] += el[i] - l["since"]; l["on"] = False
                if not e["on"]: e["on"] = True; e["since"] = el[i]
        elif sc[i] and a1[i] in pl:
            d = pl[a1[i]]; d["pts"] += int(sv[i])
            if not isft[i]:
                tx = txt[i] or ""
                if "assists" in tx and a2[i] in pl: pl[a2[i]]["ast"] += 1
        elif T in ("Offensive Rebound", "Defensive Rebound") and a1[i] in pl:
            pl[a1[i]]["reb"] += 1
    # close out minutes at end of regulation / game
    end = el[-1] if n else 0.0
    for d in pl.values():
        if d["on"]: d["mins"] += end - d["since"]
    while gi < ngrid and n:
        if GRID[gi] <= min(end, 2880.0): snap_at(GRID[gi], n - 1)
        gi += 1
    rec = [(a, d["team"], d["pts"], d["reb"], d["ast"], d["mins"] / 60.0, d["b_pts"], d["b_reb"], d["b_ast"], d["box_min"], d["start"])
           for a, d in pl.items()]
    return rec, snaps


def main():
    g = pd.read_parquet(f"{ROOT}/games.parquet")
    g = g[g.pbp_complete & (g.season <= 2027)]
    box = pd.read_parquet(f"{ROOT}/player_box.parquet")
    box = box[(box.minutes.fillna(0) > 0) & ~box.dnp.fillna(False)]
    rec_all = []; snap_all = []
    cols = ["espn_id", "period", "game_sec_elapsed", "secs_left_game", "margin", "score_value", "scoring_play", "type_text",
            "text", "is_ft", "a1", "a2"]
    for f in sorted(glob.glob(f"{ROOT}/plays/season=*/part.parquet")):
        s = int(f.split("season=")[1].split("/")[0])
        P = pd.read_parquet(f, columns=cols)
        P = P[P.espn_id.isin(g.espn_id)]
        bx = box[box.espn_id.isin(P.espn_id.unique())]
        bg = dict(tuple(bx.groupby("espn_id")))
        hid = dict(zip(g.espn_id, g.h_id))
        for eid, pp in P.groupby("espn_id", sort=False):
            if eid not in bg: continue
            rec, sn = run_game(pp, bg[eid], hid[eid])
            for r in rec: rec_all.append((eid, s) + r)
            for x in sn: snap_all.append((eid, s) + x)
        print("season", s, len(rec_all), len(snap_all), flush=True)
    rec = pd.DataFrame(rec_all, columns=["espn_id", "season", "athlete_id", "team_id", "s_pts", "s_reb", "s_ast", "s_min",
                                         "b_pts", "b_reb", "b_ast", "b_min", "starter"])
    rec.to_parquet(f"{ROOT}/player_recon.parquet", compression="zstd", index=False)
    sn = pd.DataFrame(snap_all, columns=["espn_id", "season", "athlete_id", "team_id", "elapsed", "pts", "reb", "ast",
                                         "mins", "on_court", "starter", "margin_home", "secs_left"])
    sn = sn.merge(rec[["espn_id", "athlete_id", "b_pts", "b_reb", "b_ast", "s_pts", "s_reb", "s_ast", "b_min"]],
                  on=["espn_id", "athlete_id"])
    for c in ["elapsed", "mins", "secs_left", "b_min"]: sn[c] = sn[c].astype(np.float32)
    for c in ["pts", "reb", "ast", "margin_home"]: sn[c] = sn[c].astype(np.int16)
    sn.to_parquet(f"{ROOT}/player_snaps.parquet", compression="zstd", index=False)
    print("snaps", len(sn))


if __name__ == "__main__":
    main()
