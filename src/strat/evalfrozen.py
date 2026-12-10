"""Evaluate the frozen configs on a World (used for VAL and, identically, for HOLD).  Returns markdown + dict of headline metrics."""
import json, numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from analysis import *
import frozen as FZ


def pass_bar(w, cfg, base, st, pl):
    """PREREG pass bar checks.  st = stress table, pl = placebo table."""
    row = lambda lab: st[st.label == lab].iloc[0]
    fav = pl[pl.strategy.str.startswith("placebo: buy market favourite")]
    rnd = pl[pl.strategy.str.startswith("placebo: random")]
    checks = {
        "Sharpe200 >= 5": base["sharpe200"] >= 5,
        "game-clustered t >= 3": base["t_game"] >= 3,
        "mean >= +0.5c/share net": base["c_per_share"] >= 0.5,
        "positive with +1c slip": row("slip +1c").c_per_share > 0,
        "positive without top 10 games": base["pnl_ex_top10"] > 0,
        "positive at d=30s": row("d=30").pnl > 0,
        "beats random-side placebo": base["c_per_share"] > rnd.c_per_share.max() if len(rnd) else False,
        "beats favourite placebo (c/share)": base["c_per_share"] > fav.c_per_share.max() if len(fav) else False,
    }
    return checks


def evaluate(w, tag, out_dir, with_hand=True, with_compound=True, overrides=None):
    out = [f"# {tag} tables (generated)\n\nWorld: {w.info}\n"]
    head = {}
    eq = {}
    for nm, cfg in FZ.CONFIGS.items():
        cfg = {**dict(cfg), **(overrides or {})}
        out.append(f"\n## {nm}\n\ncfg: `{cfg}`\n")
        fl = run_config(w, cfg)
        base = daily_stats(fl, w.days)
        if not base.get("n"):
            out.append("NO TRADES\n"); head[nm] = dict(n=0); continue
        out.append("### Base (fills before the game's last ESPN play)\n" + md(pd.DataFrame([base])[["n", "games", "trades_per_day", "pnl", "pnl_per_day", "cost_per_day", "c_per_share", "win_rate", "sharpe200", "sharpe252", "sharpe365", "t_game", "worst_game", "best_game", "pnl_ex_top10", "avg_px"]]))
        st = stress_table(w, cfg); out.append("### Stress\n" + md(st))
        out.append("### By market type\n" + md(type_table(fl)))
        out.append("### By month\n" + md(month_table(fl)))
        out.append("### Post-buzzer split\n" + md(post_table(w, cfg)) + f"\nsignal timing: {signal_timing(w, cfg)}\n")
        pt, bm = placebo_table(w, cfg)
        out.append("### Placebos\n" + md(pt) + "\nPrice-matched (fill price bucket) model vs favourite-placebo:\n" + md(bm))
        chk = pass_bar(w, cfg, base, st, pt)
        out.append("### PREREG pass bar\n" + md(pd.DataFrame([dict(check=k, passed=bool(v)) for k, v in chk.items()])))
        h = dict(base); h["checks"] = {k: bool(v) for k, v in chk.items()}
        if with_compound:
            ct, fa = compounding_table(w, cfg, f_grid=(FZ.F_STAR[nm],), B0s=(100, 1000, 10000))
            out.append(f"### Compounding at frozen f={FZ.F_STAR[nm]}\n" + md(ct) + "\nCapacity curve:\n" + md(capacity_curve(w, cfg, fa, FZ.F_STAR[nm])))
            h["compound"] = ct.to_dict("records")
        if with_hand:
            out.append("### Hand-checks (3 per market type)\n")
            for hh in hand_checks(w, cfg):
                pl = hh.pop("play"); tp = hh.pop("tape")
                out.append("```\n" + json.dumps(hh, default=str) + "\nESPN plays around the signal state:\n" + pl.to_string() + "\nraw tape +-3s of fill:\n" + tp.to_string() + "\n```\n")
        head[nm] = h
        fl.to_csv(f"{out_dir}/{tag.lower()}_fills_{nm}.csv", index=False)
        eq[nm] = fl.groupby("day").pnl.sum().reindex(w.days, fill_value=0.0).cumsum()
    fig, ax = plt.subplots(figsize=(9, 4.5))
    for nm, d in eq.items(): ax.plot(pd.to_datetime(d.index), d.values, label=nm)
    ax.set_title(f"{tag} cumulative P&L at $50/signal cap (fills before game end)"); ax.legend(); ax.set_ylabel("$"); fig.autofmt_xdate(); fig.tight_layout()
    fig.savefig(f"{out_dir}/{tag.lower()}_equity.png", dpi=110)
    open(f"{out_dir}/{tag}_tables.md", "w").write("\n".join(out))
    json.dump(head, open(f"{out_dir}/{tag.lower()}_headline.json", "w"), default=float, indent=1)
    return head
