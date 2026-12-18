#!/usr/bin/env python3
"""Point-in-time team-strength features for every NBA game 2019-20 .. latest (from ESPN scoreboard results only).
All features for game g use ONLY games with tip time strictly before g's tip time.
Output: /home/user/nbadata/predict/team_features.parquet
Model pieces
  * online margin rating r (Elo-on-margin), season carry-over shrink, home-court term
  * schedule: rest days, back-to-back, 3-in-4, travel distance (km), time-zone shift, altitude
  * totals: league-mean + team 'total tendency' (pace x scoring) online, with decay
Hyper-parameters are fit ONLY on games before 2025-10-01 (fit_hparams) and frozen."""
import json, math, sys
import numpy as np, pandas as pd

SB = '/home/user/nbadata/espn/index/scoreboard.jsonl'
OUT = '/home/user/nbadata/predict/team_features.parquet'
# espn_id(team) -> (lat, lon, utc_offset_std, altitude_m)
LOC = {1: (33.757, -84.396, -5, 320), 17: (40.683, -73.975, -5, 10), 2: (42.366, -71.062, -5, 5), 30: (35.225, -80.839, -5, 220),
       4: (41.881, -87.674, -6, 180), 5: (41.496, -81.688, -5, 200), 6: (32.790, -96.810, -6, 130), 7: (39.749, -105.008, -7, 1610),
       8: (42.341, -83.055, -5, 180), 9: (37.768, -122.388, -8, 5), 10: (29.681, -95.362, -6, 15), 11: (39.764, -86.156, -5, 218),
       12: (34.043, -118.267, -8, 90), 13: (34.043, -118.267, -8, 90), 29: (35.138, -90.051, -6, 80), 14: (25.781, -80.187, -5, 2),
       15: (43.045, -87.917, -6, 180), 16: (44.980, -93.276, -6, 250), 3: (29.949, -90.082, -6, 2), 18: (40.751, -73.994, -5, 10),
       25: (35.463, -97.515, -6, 380), 19: (28.539, -81.384, -5, 30), 20: (39.901, -75.172, -5, 10), 21: (33.446, -112.071, -7, 330),
       22: (45.532, -122.667, -8, 15), 23: (38.580, -121.500, -8, 10), 24: (29.427, -98.437, -6, 200), 28: (43.643, -79.379, -5, 76),
       26: (40.768, -111.901, -7, 1290), 27: (38.898, -77.021, -5, 5)}
HP = dict(k=0.045, carry=0.70, hca=2.3, tk=0.030, tcarry=0.5)   # overwritten by fit_hparams result file if present
HPF = '/home/user/nbadata/predict/hparams.json'


def km(a, b):
    la1, lo1, la2, lo2 = map(math.radians, (a[0], a[1], b[0], b[1]))
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin((lo2 - lo1) / 2) ** 2
    return 6371 * 2 * math.asin(math.sqrt(h))


def load_games():
    rows = [json.loads(l) for l in open(SB)]
    d = pd.DataFrame(rows)
    d = d[d.stype.isin([2, 3, 5]) & (d.status == 'STATUS_FINAL')].copy()
    d['tip'] = pd.to_datetime(d.date, utc=True).astype('int64') // 10**9 if d.date.dtype != 'int64' else d.date
    d['tip'] = (pd.to_datetime(d.date, utc=True).astype('datetime64[s, UTC]').astype('int64'))
    d['h_id'] = d.h_id.astype(int); d['a_id'] = d.a_id.astype(int)
    d['hs'] = d.h_score.astype(int); d['as_'] = d.a_score.astype(int)
    d = d[d.h_id.isin(LOC) & d.a_id.isin(LOC)]
    return d.drop_duplicates('espn_id').sort_values(['tip', 'espn_id']).reset_index(drop=True)


def run(hp=None, g=None):
    hp = hp or HP
    g = load_games() if g is None else g
    r = {t: 0.0 for t in LOC}; tt = {t: 0.0 for t in LOC}
    last = {t: None for t in LOC}; hist = {t: [] for t in LOC}; lastloc = {t: None for t in LOC}
    L = 225.0; seas = None; out = []; nseason = {t: 0 for t in LOC}
    for row in g.itertuples():
        s = row.season_year
        if s != seas:
            if seas is not None:
                mr = np.mean(list(r.values())); mt = np.mean(list(tt.values()))
                for t in r: r[t] = (r[t] - mr) * hp['carry']; tt[t] = (tt[t] - mt) * hp['tcarry']
            seas = s; nseason = {t: 0 for t in LOC}
        h, a = row.h_id, row.a_id; tip = row.tip
        def sched(t, home):
            ls = last[t]; days = (tip - ls) / 86400 if ls else 7.0
            h5 = [x for x in hist[t] if tip - x < 4 * 86400]; h6 = [x for x in hist[t] if tip - x < 6 * 86400]
            pl = lastloc[t]; here = LOC[h]
            dist = km(pl, here) if pl else 0.0; tz = (here[2] - LOC[pl_id(t, lastloc, LOC)][2]) if pl else 0
            return dict(rest=min(days, 7.0), b2b=int(days < 1.6), g4=len(h5) + 1, g6=len(h6) + 1, dist=dist, tz=tz)
        sh, sa = sched(h, True), sched(a, False)
        alt = LOC[h][3] - LOC[a][3]
        neutral = bool(getattr(row, 'neutral', False))
        pm = r[h] - r[a] + (0 if neutral else hp['hca'])
        et = L + tt[h] + tt[a]
        out.append(dict(espn_id=row.espn_id, tip=tip, season=s, stype=row.stype, h_id=h, a_id=a, pre_margin=pm, r_h=r[h], r_a=r[a], exp_total=et,
                        n_h=nseason[h], n_a=nseason[a], neutral=neutral, alt=alt,
                        **{f'h_{k}': v for k, v in sh.items()}, **{f'a_{k}': v for k, v in sa.items()},
                        margin=row.hs - row.as_, total=row.hs + row.as_))
        # update after game
        err = (row.hs - row.as_) - pm
        k = hp['k'] * (1.0 if row.stype == 2 else 1.0)
        r[h] += k * err; r[a] -= k * err
        te = (row.hs + row.as_) - et
        tt[h] += hp['tk'] * te; tt[a] += hp['tk'] * te
        L += 0.002 * ((row.hs + row.as_) - L)
        for t in (h, a):
            last[t] = tip; hist[t].append(tip); lastloc[t] = LOC[h]; nseason[t] += 1
            hist[t] = hist[t][-8:]
    return pd.DataFrame(out)


def pl_id(t, lastloc, LOC):
    for k, v in LOC.items():
        if v == lastloc[t]: return k
    return t


if __name__ == '__main__':
    import os
    if os.path.exists(HPF): HP.update(json.load(open(HPF)))
    f = run(); f.to_parquet(OUT, index=False); print(f.shape, HP); print(f.tail(3).T)
