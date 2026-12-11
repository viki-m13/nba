#!/usr/bin/env python3
"""Assemble the totals world: game_map -> markets (with ESPN event ids), fills (all shards), per-play states, model panel; run the data checks.
Outputs in /home/user/nbadata/totals/: markets.parquet, fills.parquet, states.parquet, panel.parquet, game_map.parquet, checks.json."""
import sys, os, json, glob
sys.path.insert(0, "/home/user/nba/src/strat"); sys.path.insert(0, "/home/user/nba/src/espn")
import numpy as np, pandas as pd
from states import build_states, build_panel, bad_sync_games
OUT = "/home/user/nbadata/totals"; ESPN = "/home/user/nbadata/espn"
P2E = {'gsw': 'GS', 'nop': 'NO', 'sas': 'SA', 'nyk': 'NY', 'uta': 'UTAH', 'was': 'WSH', 'wsh': 'WSH'}
e_abbr = lambda p: P2E.get(p, p.upper())
CK = {}

m = pd.read_parquet(f"{OUT}/markets_pre.parquet")
# ---- game map via ESPN scoreboard
sb = pd.DataFrame([json.loads(l) for l in open(f"{ESPN}/index/scoreboard.jsonl")]).drop_duplicates("espn_id", keep="last")
sb = sb[sb.stype.isin([2, 3, 5]) & (sb.status == "STATUS_FINAL")]
sb["day"] = pd.to_datetime(sb.sb_date, format="%Y%m%d")
gm = m.groupby(["game_date", "away", "home"]).agg(game_start_ts=("game_start_ts", "median")).reset_index()
rows = []
for r in gm.itertuples():
    gd = pd.Timestamp(r.game_date)
    best = None
    for swap in (False, True):
        a, h = (e_abbr(r.home), e_abbr(r.away)) if swap else (e_abbr(r.away), e_abbr(r.home))
        c = sb[(sb.a_abbr == a) & (sb.h_abbr == h)].copy()
        if len(c):
            c["dd"] = (c.day - gd).abs().dt.days; c = c.sort_values(["dd", "date"])
            if c.iloc[0].dd <= 1: best = (c.iloc[0], swap); break
    rows.append(dict(game_date=r.game_date, away=r.away, home=r.home, espn_event_id=None if best is None else best[0].espn_id, swapped=None if best is None else best[1],
                     espn_final=None if best is None else best[0].status))
G = pd.DataFrame(rows); G.to_parquet(f"{OUT}/game_map.parquet")
CK["games_poly"] = len(G); CK["games_matched"] = int(G.espn_event_id.notna().sum()); CK["games_swapped"] = int(G.swapped.fillna(False).sum())
CK["unmatched"] = G[G.espn_event_id.isna()][["game_date", "away", "home"]].astype(str).values.tolist()[:40]
m = m.merge(G[["game_date", "away", "home", "espn_event_id"]], on=["game_date", "away", "home"], how="left")
# ---- fills
fs = [f for f in sorted(glob.glob(f"{OUT}/shards/b*.parquet")) if os.path.getsize(f) > 1000]
f = pd.concat([pd.read_parquet(x) for x in fs], ignore_index=True)
f = f.rename(columns={"maker_w": "maker_id", "taker_w": "taker_id"}).drop(columns=["txh"])
f = f.drop_duplicates(); f["market_id"] = f.market_id.astype("int64")
f.to_parquet(f"{OUT}/fills.parquet", compression="zstd", index=False)
st = f.groupby("market_id").agg(n_fills=("ts", "size"), shares=("size", "sum"), first_ts=("ts", "min"), last_ts=("ts", "max"))
m = m.merge(st, on="market_id", how="left"); m["n_fills"] = m.n_fills.fillna(0).astype(int); m["shares"] = m.shares.fillna(0.0)
m["market_id"] = m.market_id.astype("int64")
# completeness vs Gamma volume
v = m[m.gamma_volume > 0]; rel = (v.shares - v.gamma_volume).abs() / v.gamma_volume
CK["completeness"] = dict(n_vol_markets=len(v), within1pct=int((rel <= 0.01).sum()), within5pct=int((rel <= 0.05).sum()), zero_fills=int((v.n_fills == 0).sum()))
mo = m.assign(mo=m.game_date.str[:7]).groupby("mo").agg(markets=("market_id", "size"), with_fills=("n_fills", lambda s: int((s > 0).sum())), fills=("n_fills", "sum"), shares=("shares", "sum"))
mo["usd_M"] = (f.assign(mo=pd.to_datetime(f.ts, unit="s").dt.strftime("%Y-%m"), u=f["size"] * f.yes_price).groupby("mo").u.sum() / 1e6)
# month by game date is what matters; also fills by calendar month
CK["by_month"] = mo.reset_index().round(2).to_dict("records")
# ---- ESPN states
me = m[m.espn_event_id.notna() & (m.n_fills > 0)]
S = build_states(me.espn_event_id.unique(), seasons=(2026, 2027)); S.to_parquet(f"{OUT}/states.parquet")
g = pd.read_parquet(f"{ESPN}/corpus/games.parquet").set_index("espn_id")
# ---- outcome check vs ESPN
fin = S.groupby("espn_id").agg(ft=("cur_total", "max"), h1=("h1_total", "first"), n=("seq", "size"))
fin["ft_games"] = (g.h_score + g.a_score).reindex(fin.index)
CK["espn_total_mismatch_games"] = int((fin.ft != fin.ft_games).sum())
mm = m[m.espn_event_id.notna() & m.yes_final.isin([0.0, 1.0])].copy()
tot = fin.ft_games.reindex(mm.espn_event_id.values).values; h1 = fin.h1.reindex(mm.espn_event_id.values).values
x = np.where(mm.market_type.values == "total", tot, h1)
exp = (x > mm.line.values).astype(float)
ok = ~np.isnan(x)
mm["exp"] = exp; mm["ok"] = ok; mm["match"] = (mm.exp == mm.yes_final)
for t, d in mm[mm.ok].groupby("market_type"):
    CK[f"outcome_check_{t}"] = dict(n=len(d), match=int(d.match.sum()), pct=round(100 * d.match.mean(), 3))
CK["outcome_check_all"] = dict(n=int(mm.ok.sum()), match=int(mm[mm.ok].match.sum()), pct=round(100 * mm[mm.ok].match.mean(), 3), no_espn=int((~mm.ok).sum()))
CK["outcome_mismatch_sample"] = mm[mm.ok & ~mm.match][["slug", "line", "yes_final", "exp", "market_type"]].head(10).astype(str).values.tolist()
CK["unresolved_markets_with_fills"] = int(((m.n_fills > 0) & ~m.yes_final.isin([0.0, 1.0])).sum())
m.to_parquet(f"{OUT}/markets.parquet", compression="zstd", index=False)
# ---- panel (exclude unresolved + bad-sync games)
bad = bad_sync_games(me, S); CK["bad_sync_games"] = len(bad)
incomplete = set(fin.index[(fin.ft != fin.ft_games)]) | set(g.index[~g.pbp_complete.astype(bool)])   # play-by-play does not reproduce the final score: exact locks would be unsafe
CK["pbp_incomplete_games_excluded"] = len(incomplete & set(me.espn_event_id)); bad = bad | incomplete
mp = me[~me.espn_event_id.isin(bad) & me.yes_final.isin([0.0, 1.0])].reset_index(drop=True)
P = build_panel(mp, S.reset_index(drop=True), kinds=("total", "1h_total"))
P.to_parquet(f"{OUT}/panel.parquet")
CK["panel_rows"] = len(P); CK["panel_markets"] = int(P.market_id.nunique()); CK["markets_traded_used"] = len(mp)
json.dump(CK, open(f"{OUT}/checks.json", "w"), indent=1, default=str)
print(json.dumps({k: v for k, v in CK.items() if k != "by_month"}, indent=1, default=str)[:3500])
