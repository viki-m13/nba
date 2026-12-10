import pandas as pd, numpy as np, json
OUT = "/home/user/nba/results/exec"
M = pd.read_csv(f"{OUT}/exec_main.csv"); S = pd.read_csv(f"{OUT}/exec_sens.csv"); F = pd.read_csv(f"{OUT}/exec_fixed.csv"); MO = pd.read_csv(f"{OUT}/exec_months.csv")
def md(df):
    cols = list(df.columns); out = ["| " + " | ".join(cols) + " |", "|" + "|".join(["---"] * len(cols)) + "|"]
    for _, r in df.iterrows(): out.append("| " + " | ".join(str(v) for v in r.values) + " |")
    return "\n".join(out)
def f0(x): return f"{x:,.0f}"
def f1(x): return f"{x:.1f}"
def f2(x): return f"{x:.2f}"
def trade_tab(df):
    o = pd.DataFrame({"d (s)": df.d, "slip (c)": (df.slip * 100).map(lambda v: f"{v:g}"), "trades": df.n.map(f0), "trades/day": df.trades_per_day.map(f1), "c/share": df.c_per_share.map(f2),
                      "win": (100 * df.win_rate).map(f1) + "%", "Sharpe": df.sharpe200.map(f2), "$/day @$50 cap": df.pnl_per_day.map(f1), "worst game $": df.worst_game.map(f0), "max DD $": df.max_dd.map(f0)})
    return md(o)
def comp_tab(df):
    o = pd.DataFrame({"d (s)": df.d, "slip (c)": (df.slip * 100).map(lambda v: f"{v:g}")})
    for b, nm in ((100, "$100"), (1000, "$1k"), (10000, "$10k")):
        o[f"{nm} geo %/day"] = df[f"c{b}_geo_pct_day"].map(f2); o[f"{nm} final $"] = df[f"c{b}_final"].map(f0); o[f"{nm} maxDD %"] = df[f"c{b}_max_dd_pct"].map(f0)
    o["book-bound % ($100/$1k/$10k)"] = df.c100_book_bound_pct.map(f0) + "/" + df.c1000_book_bound_pct.map(f0) + "/" + df.c10000_book_bound_pct.map(f0)
    o["bankroll where capacity binds (p25 / median / p75)"] = "$" + df.capbind_cap_p25.map(f0) + " / $" + df.capbind_cap_med.map(f0) + " / $" + df.capbind_cap_p75.map(f0)
    return md(o)
parts = {}
for model in ("first", "sweep"):
    for pd_ in ("plat", "nopl"):
        x = M[(M.model == model) & (M.pdelay == pd_)].sort_values(["d", "slip"])
        parts[f"{model}_{pd_}_trade"] = trade_tab(x); parts[f"{model}_{pd_}_comp"] = comp_tab(x)
        y = x[x.slip == 0.005]
        parts[f"{model}_{pd_}_trade05"] = trade_tab(y); parts[f"{model}_{pd_}_comp05"] = comp_tab(y)
# sensitivity table
s = S.copy()
so = pd.DataFrame({"row": s.name, "trades": s.n.map(f0), "t/day": s.trades_per_day.map(f1), "c/share": s.c_per_share.map(f2), "win": (100 * s.win_rate).map(f1) + "%", "Sharpe": s.sharpe200.map(f2),
                   "$/day @$50": s.pnl_per_day.map(f1), "$100 geo %/d": s.c100_geo_pct_day.map(f2), "$100 final": s.c100_final.map(f0), "$100 DD%": s.c100_max_dd_pct.map(f0),
                   "$1k geo %/d": s.c1000_geo_pct_day.map(f2), "$10k geo %/d": s.c10000_geo_pct_day.map(f2)})
parts["sens"] = md(so)
fo = pd.DataFrame({"config": F.config, "platform delay": F.pdelay, "d (s)": F.d, "trades": F.n.map(f0), "t/day": F.trades_per_day.map(f1), "c/share": F.c_per_share.map(f2), "Sharpe": F.sharpe200.map(f2),
                   "$/day @$50": F.pnl_per_day.map(f1), "$100 geo %/d": F.c100_geo.map(f2), "$100 final": F.c100_final.map(f0), "$100 DD%": F.c100_dd.map(f0)})
parts["fixed"] = md(fo[fo["platform delay"] == "plat"])
parts["fixed_nopl"] = md(fo[fo["platform delay"] == "nopl"])
mo = pd.DataFrame({"month": MO.month, "chosen config": MO.cfg, "platform delay D (s)": MO.D.astype(str), "fee rate": MO.fee_mode, "game days": MO.n_days, "trades": MO.trades, "c/share": MO.c_per_share.map(f2), "win": (100 * MO.win).map(f1) + "%", "P&L @$50 cap": MO.pnl_at_cap.map(f0)})
parts["months"] = md(mo)
json.dump(parts, open("/home/user/nbadata/exec_cache/report_parts.json", "w"))
print({k: len(v) for k, v in parts.items()})
