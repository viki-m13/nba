import sys, json, numpy as np, pandas as pd
sys.path.insert(0, "/home/user/nba/src/maker")
import grid as G
O = "/home/user/nbadata/maker"; R = "/home/user/nba/results/maker"
games = json.load(open("/home/user/nbadata/live/tonight.json"))
# 1) dev grid table (selection evidence)
Fd = pd.read_parquet(f"{O}/dev_grid_fills.parquet"); Sd = G.summarize(Fd, list(range(6))); Sd.to_csv(f"{R}/p1_dev_grid.csv", index=False)
Fp = pd.read_parquet(f"{O}/dev_placebo_fills.parquet"); Sp = G.summarize(Fp, list(range(6))); Sp.to_csv(f"{R}/p1_dev_placebos.csv", index=False)
print(Sd.round(1).to_string(index=False))
# 2) held-out bootstrap (clusters = games) for A|L50, B|L50 and A|D10s
F = pd.read_parquet(f"{O}/final_fills_mo.parquet"); HO = list(range(6, 13)); rng = np.random.default_rng(0)
def boot(cfg, col="pnl", n=4000):
    g = F[(F.cfg == cfg) & F.game.isin(HO)]
    num = g.groupby("game")[col].sum().reindex(HO).fillna(0.0).values; sh = g.groupby("game").sh.sum().reindex(HO).fillna(0.0).values
    tot = []; cps = []
    for _ in range(n):
        ix = rng.integers(0, len(HO), len(HO)); tot.append(num[ix].sum()); cps.append(100 * num[ix].sum() / sh[ix].sum())
    return np.percentile(tot, [2.5, 50, 97.5]), np.percentile(cps, [2.5, 50, 97.5])
def boot_mo(cfg, col="mo60s", n=4000):
    g = F[(F.cfg == cfg) & F.game.isin(HO) & F[col].notna()]
    a = (g.sh * g[col]).groupby(g.game).sum().reindex(HO).fillna(0).values; w = g.groupby("game").sh.sum().reindex(HO).fillna(0).values; v = []
    for _ in range(n):
        ix = rng.integers(0, len(HO), len(HO)); v.append(100 * a[ix].sum() / w[ix].sum())
    return np.percentile(v, [2.5, 50, 97.5])
rows = []
for cfg in ["A|L50", "B|L50", "A|D10s", "B|D10s", "A|noanc", "B|noanc"]:
    t, c = boot(cfg); m = boot_mo(cfg); rows.append(dict(cfg=cfg, pnl_lo=t[0], pnl_med=t[1], pnl_hi=t[2], cps_lo=c[0], cps_hi=c[2], mo60_lo=m[0], mo60_med=m[1], mo60_hi=m[2]))
B = pd.DataFrame(rows); B.to_csv(f"{R}/p1_heldout_bootstrap.csv", index=False); print(B.round(2).to_string(index=False))
# 3) time to deploy cap, capital
rows = []
for gi in range(13):
    g = F[(F.cfg == "A|L50") & (F.game == gi)].sort_values("t"); cum = (g.sh * g.price).cumsum().values
    if not len(g): continue
    t0 = g.t.iloc[0]; k = np.searchsorted(cum, 350)
    rows.append(dict(game=gi, first_fill_utc=pd.to_datetime(t0, unit="ms").strftime("%H:%M:%S"), minutes_first_to_350usd=(g.t.iloc[min(k, len(g) - 1)] - t0) / 6e4 if k < len(g) else np.nan, total_cost=cum[-1]))
T = pd.DataFrame(rows); T.to_csv(f"{R}/p1_cap_timing.csv", index=False); print(T.round(1).to_string(index=False))
# 4) fills csv for headline
cols = ["cfg", "game", "t", "tplace", "j", "mtype", "price", "sh", "ahead0", "through", "prsz", "payoff", "pnl", "mo0s", "mo10s", "mo60s"]
F[F.cfg.isin(["A|L50", "B|L50"])][cols].to_csv(f"{R}/p1_fills_headline.csv", index=False)
# 5) fill-model variant & latency table (heldout)
S = pd.read_csv(f"{R}/p1_summary.csv"); H = S[(S.split == "heldout") & ~S.cfg.str.contains("rand")]
r = S[(S.split == "heldout") & S.cfg.str.contains("rand")].copy(); r["base"] = r.cfg.str.split("|").str[0]
print(r.groupby("base")[["pnl", "c_per_sh", "pnl_rebate"]].agg(["mean", "std"]).round(2))
r2 = S[(S.split == "dev") & S.cfg.str.contains("rand")].copy(); r2["base"] = r2.cfg.str.split("|").str[0]; print(r2.groupby("base")[["pnl", "c_per_sh"]].agg(["mean", "std"]).round(2))
