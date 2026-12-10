#!/usr/bin/env python3
"""Coverage tables, wallclock-gap statistics, player-stream reconciliation, random-game verification."""
import glob, json, numpy as np, pandas as pd
ROOT = "/home/user/nbadata/espn/corpus"; R = "/home/user/nba/results/espn"
g = pd.read_parquet(f"{ROOT}/games.parquet")
g["ge300"] = g.n_plays >= 300
cov = g.groupby(["season_label"]).agg(games=("espn_id", "size"), reg=("season_type", lambda s: (s == "REG").sum()),
        playin=("season_type", lambda s: (s == "PLAYIN").sum()), post=("season_type", lambda s: (s == "POST").sum()),
        pct_wallclock=("wallclock_available", lambda s: 100 * s.mean()), pct_ge300_plays=("ge300", lambda s: 100 * s.mean()),
        pct_pbp_complete=("pbp_complete", lambda s: 100 * s.mean()), pct_ot=("n_periods", lambda s: 100 * (s > 4).mean()),
        pct_pickcenter=("pc_ou", lambda s: 100 * s.notna().mean()), mean_plays=("n_plays", "mean")).reset_index()
cov.loc[len(cov)] = ["TOTAL", len(g), (g.season_type == "REG").sum(), (g.season_type == "PLAYIN").sum(), (g.season_type == "POST").sum(),
                     100 * g.wallclock_available.mean(), 100 * g.ge300.mean(), 100 * g.pbp_complete.mean(), 100 * (g.n_periods > 4).mean(),
                     100 * g.pc_ou.notna().mean(), g.n_plays.mean()]
cov.to_csv(f"{R}/coverage_by_season.csv", index=False); print(cov.round(2).to_string())
# wallclock stats
P = pd.concat([pd.read_parquet(f, columns=["espn_id", "seq", "wallclock_ts", "game_sec_elapsed", "period", "scoring_play", "type_text", "is_ft"]).assign(season=int(f.split("season=")[1].split("/")[0]))
               for f in sorted(glob.glob(f"{ROOT}/plays/season=*/part.parquet"))])
P = P.sort_values(["espn_id", "seq"])
d = P.groupby("espn_id")
P["dw"] = d.wallclock_ts.diff().astype(float); P["dg"] = d.game_sec_elapsed.diff()
rows = []
for s, x in P.groupby("season"):
    w = x.dw.dropna()
    rows.append(dict(season=s, n=len(w), frac_same_second=float((w == 0).mean()), p50=float(w.quantile(.5)), p90=float(w.quantile(.9)), p99=float(w.quantile(.99)),
                     p999=float(w.quantile(.999)), frac_backward=float((w < 0).mean()), frac_gap_gt_60s=float((w > 60).mean()),
                     median_gap_scoring=float(x.dw[x.scoring_play].median()), frac_missing_wallclock=float(x.wallclock_ts.isna().mean())))
wc = pd.DataFrame(rows); wc.to_csv(f"{R}/wallclock_gap_stats.csv", index=False); print(wc.round(4).to_string())
# live-play (no stoppage proxies): consecutive plays with game-clock advance dg>0 -> wallclock-per-game-second ratio
live = P[(P.dg > 0) & (P.dg <= 30) & P.dw.between(0, 120)]
ratio = (live.groupby("season").apply(lambda x: x.dw.sum() / x.dg.sum(), include_groups=False)).rename("wallclock_s_per_game_s_ratio")
# per game duration: tip -> last play wallclock
gd = P.groupby("espn_id").agg(first=("wallclock_ts", "min"), last=("wallclock_ts", "max")); gd["dur_min"] = (gd["last"] - gd["first"]) / 60
dur = gd.dur_min.describe(percentiles=[.05, .5, .95]); print(dur); ratio.to_csv(f"{R}/wallclock_ratio.csv")
# quantization & batching: fraction of plays whose wallclock equals prior play's second during live plays (dg>0)
live2 = P[(P.dg > 0) & P.dw.notna()]
batch = live2.groupby("season").apply(lambda x: float((x.dw == 0).mean()), include_groups=False)
print("live plays sharing a wallclock second with the previous play:", batch.round(3).to_dict())
json.dump(dict(game_duration_min=dur.to_dict(), ratio=ratio.to_dict(), live_same_second_frac=batch.to_dict()), open(f"{R}/wallclock_extra.json", "w"), indent=1)
# play-vs-clock lag proxy: wallclock gap between consecutive plays minus game-clock gap, for live-action pairs (dg 1..24, no timeout)
lp = P[(P.dg >= 1) & (P.dg <= 24) & P.dw.between(-5, 200)]
lp = lp.assign(excess=lp.dw - lp.dg)
q = lp.groupby("season").excess.quantile([.1, .5, .9]).unstack(); q.to_csv(f"{R}/wallclock_excess_over_gameclock.csv"); print(q.round(2))
# player-stream reconciliation
rc = pd.read_parquet(f"{ROOT}/player_recon.parquet")
rr = []
for s, x in rc.groupby("season"):
    rr.append(dict(season=s, n_player_games=len(x), pts_exact=float((x.s_pts == x.b_pts).mean()), reb_exact=float((x.s_reb == x.b_reb).mean()),
                   ast_exact=float((x.s_ast == x.b_ast).mean()), all3_exact=float(((x.s_pts == x.b_pts) & (x.s_reb == x.b_reb) & (x.s_ast == x.b_ast)).mean()),
                   min_mae=float((x.s_min - x.b_min).abs().mean()), min_within1=float(((x.s_min - x.b_min).abs() <= 1).mean())))
rr.append(dict(season="ALL", n_player_games=len(rc), pts_exact=float((rc.s_pts == rc.b_pts).mean()), reb_exact=float((rc.s_reb == rc.b_reb).mean()),
               ast_exact=float((rc.s_ast == rc.b_ast).mean()), all3_exact=float(((rc.s_pts == rc.b_pts) & (rc.s_reb == rc.b_reb) & (rc.s_ast == rc.b_ast)).mean()),
               min_mae=float((rc.s_min - rc.b_min).abs().mean()), min_within1=float(((rc.s_min - rc.b_min).abs() <= 1).mean())))
rr = pd.DataFrame(rr); rr.to_csv(f"{R}/player_reconciliation.csv", index=False); print(rr.round(4).to_string())
