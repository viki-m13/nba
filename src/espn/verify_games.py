#!/usr/bin/env python3
"""Verify 3 random 2025-26 games: last-play scores == header final scores; wallclocks monotone; elapsed monotone."""
import glob, numpy as np, pandas as pd, json
ROOT = "/home/user/nbadata/espn/corpus"
g = pd.read_parquet(f"{ROOT}/games.parquet"); g = g[g.season == 2026]
pick = g.sample(3, random_state=20261209)
p = pd.read_parquet(f"{ROOT}/plays/season=2026/part.parquet")
res = []
for r in pick.itertuples():
    x = p[p.espn_id == r.espn_id].sort_values("seq")
    w = x.wallclock_ts.astype(float).values
    res.append(dict(espn_id=r.espn_id, date=str(r.date_utc), matchup=f"{r.a_abbr}@{r.h_abbr}", header_final=f"{int(r.a_score)}-{int(r.h_score)}",
                    last_play_final=f"{int(x.away_score.iloc[-1])}-{int(x.home_score.iloc[-1])}",
                    scores_equal=bool(x.home_score.iloc[-1] == r.h_score and x.away_score.iloc[-1] == r.a_score),
                    n_plays=len(x), wallclock_nonmissing=float(np.isfinite(w).mean()),
                    wallclock_monotone_nondecreasing=bool(np.all(np.diff(w[np.isfinite(w)]) >= 0)),
                    n_wallclock_backward_steps=int((np.diff(w[np.isfinite(w)]) < 0).sum()),
                    elapsed_monotone=bool(np.all(np.diff(x.game_sec_elapsed.values) >= 0)),
                    scores_monotone=bool(np.all(np.diff(x.home_score.values) >= 0) and np.all(np.diff(x.away_score.values) >= 0)),
                    tip_to_end_min=float((np.nanmax(w) - np.nanmin(w)) / 60), n_periods=int(x.period.max())))
print(json.dumps(res, indent=1)); json.dump(res, open("/home/user/nba/results/espn/verify_3_random_games_2025_26.json", "w"), indent=1)
