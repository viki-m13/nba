import sys, json, gzip, glob, numpy as np, pandas as pd
sys.path.insert(0, "/home/user/nba/src/maker")
from markout import add_markouts
D = "/home/user/nbadata/live"; O = "/home/user/nbadata/maker"; R = "/home/user/nba/results/maker"
games = json.load(open(f"{D}/tonight.json"))
espn = {}
for f in sorted(glob.glob(f"{D}/espn/espn_*.jsonl.gz")):
    for l in gzip.open(f, "rt"):
        try: d = json.loads(l)
        except Exception: continue
        e = espn.setdefault(d["game"], [1 << 62, 0]); e[0] = min(e[0], d["wc"]); e[1] = max(e[1], d["wc"])
hrs = {}
for gi, g in enumerate(games):
    z = np.load(f"{O}/tob_{gi}.npz"); r0, r1 = int(z["t"][0]), int(z["t"][-1]); e = espn[g["slug"]]
    hrs[gi] = max(0.0, (min(e[1], r1) - max(e[0], r0)) / 3.6e6)
DEV = list(range(6)); HO = list(range(6, 13))
F = pd.read_parquet(f"{O}/final_fills.parquet")
F = add_markouts(F, (0, 10000, 60000))
F["rebate"] = 0.15 * 0.05 * F.price * (1 - F.price) * F.sh
F.to_parquet(f"{O}/final_fills_mo.parquet")
def stats(g, gis):
    pg = g.groupby("game").pnl.sum().reindex(gis).fillna(0.0); h = sum(hrs[x] for x in gis); w = g.sh
    mo = lambda c: 100 * np.nansum(g[c] * w) / max(w[g[c].notna()].sum(), 1e-9)
    # capital: filled cost per game
    cost_g = (g.sh * g.price).groupby(g.game).sum().reindex(gis).fillna(0.0)
    return dict(games=len(gis), fills=len(g), shares=w.sum(), pnl=g.pnl.sum(), c_per_sh=100 * g.pnl.sum() / max(w.sum(), 1e-9), pnl_rebate=g.pnl.sum() + g.rebate.sum(),
                usd_per_live_hr=g.pnl.sum() / h, live_hrs=h, sharpe_proxy=(pg.mean() / pg.std(ddof=1)) if pg.std(ddof=1) > 0 else np.nan, worst_game=pg.min(), best_game=pg.max(),
                pnl_ex_best2=pg.sort_values().iloc[:-2].sum(), max_cost_game=cost_g.max(), mean_cost_game=cost_g.mean(), mo0_c=mo("mo0s"), mo10_c=mo("mo10s"), mo60_c=mo("mo60s"),
                thru_frac=(g.through * w).sum() / max(w.sum(), 1e-9), win_frac=(g.payoff * w).sum() / max(w.sum(), 1e-9))
rows = []
for split, gis in (("dev", DEV), ("heldout", HO), ("all13", DEV + HO)):
    for cfg, g in F[F.game.isin(gis)].groupby("cfg"):
        d = stats(g, gis); d.update(split=split, cfg=cfg); rows.append(d)
S = pd.DataFrame(rows)
# average random seeds
S.to_csv(f"{R}/p1_summary.csv", index=False)
pd.set_option("display.width", 300); pd.set_option("display.max_columns", 40)
cols = ["split", "cfg", "fills", "shares", "pnl", "c_per_sh", "pnl_rebate", "usd_per_live_hr", "sharpe_proxy", "worst_game", "pnl_ex_best2", "mo10_c", "mo60_c", "thru_frac", "max_cost_game"]
for split in ("dev", "heldout"):
    print(split); print(S[S.split == split][cols].round(2).to_string(index=False))
# per game & per type for headline held-out
for c in ("A|L50", "B|L50"):
    g = F[(F.cfg == c)]
    pgm = g.groupby("game").agg(pnl=("pnl", "sum"), sh=("sh", "sum")).reindex(range(13)).fillna(0); pgm["slug"] = [x["slug"] for x in games]; pgm["split"] = ["dev"] * 6 + ["heldout"] * 7; pgm["live_hrs"] = [hrs[i] for i in range(13)]
    pgm.round(2).to_csv(f"{R}/p1_per_game_{c.replace('|','_')}.csv"); print(c); print(pgm.round(2).to_string())
    pt = g.groupby(["game", "mtype"]).pnl.sum().unstack(fill_value=0).reindex(range(13)).fillna(0)
    pt.round(2).to_csv(f"{R}/p1_per_game_type_{c.replace('|','_')}.csv")
    t2 = g[g.game.isin(HO)].groupby("mtype").agg(sh=("sh", "sum"), pnl=("pnl", "sum"), mo60=("mo60s", "mean")); t2["c_per_sh"] = 100 * t2.pnl / t2.sh; print("heldout by type"); print(t2.round(2))
