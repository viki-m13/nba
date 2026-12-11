"""Conservative live projection for the NBA totals lock strategy, built from the L2 order book of the recorded night
2026-12-11 and assumed to repeat on every NBA game day (user instruction: the night is not an anomaly).

Accounts for: our own buying (walk the real ask ladder level by level, VWAP), latency (book at signal + 250 ms headline,
+50 ms reference), 0.5c slippage per share on top, Polymarket taker fee at the current sports rate 5% * p * (1-p) per share
per level, 5-share minimum, capacity = depth <= limit, capital locked until the next game day, conservative win rates
(and a correlated stress where a losing game loses ALL its bets). Paper/research only.
"""
import json, pickle, sys, numpy as np, pandas as pd

SIG = "/home/user/nbadata/live/totals_fill_signals.csv"
LAD = "/home/user/nbadata/live/totals_l2_ladders.pkl"
GAMES = json.load(open("/home/user/nbadata/live/tonight.json"))
SCHED = "/home/user/nbadata/totals/game_map.parquet"
OUT = "/home/user/nba/results/totals"
FEE, SLIP, MINSH = 0.05, 0.005, 5.0
RNG = np.random.default_rng(20261211)

sig = pd.read_csv(SIG, dtype={"tok": str})
lad = pickle.load(open(LAD, "rb"))


def ladder(r, off):
    L = lad.get((r.tok, int(r.T) + off), [])
    return [(p, s) for p, s in L if p <= r.limit + 1e-9 and s > 0]


def buy(L, budget):
    """Walk the ask ladder with a $ budget (incl. slip + fee). Returns shares, cash out (incl fee)."""
    sh = cash = 0.0
    for p, s in L:
        unit = p + SLIP + FEE * p * (1 - p)
        take = min(s, max(0.0, (budget - cash) / unit))
        if take <= 0: break
        sh += take; cash += take * unit
        if take < s: break
    if sh < MINSH: return 0.0, 0.0
    return sh, cash


# per-fill ladders (headline +250 ms, reference +50 ms)
fills = {}
for off in (50, 250):
    rows = []
    for r in sig.itertuples():
        L = ladder(r, off)
        cap_sh = sum(s for _, s in L); cap_usd = buy(L, 1e12)[1]
        rows.append(dict(game=r.game, market_id=r.market_id, side=r.side, limit=r.limit, win=r.win, L=L, cap_sh=cap_sh, cap_usd=cap_usd))
    fills[off] = pd.DataFrame(rows)

slugs = [g["slug"] for g in GAMES]
def games_of(off):
    F = fills[off]
    return [F[F.game == s].to_dict("records") for s in slugs]   # 13 templates, some empty

# schedule: real NBA game days Nov 2025 .. Dec 2026 (same span as the backtest), games per day
gm = pd.read_parquet(SCHED); d = pd.to_datetime(gm.game_date)
per_day = d[d >= "2025-11-01"].groupby(d.dt.date).size().values
NDAYS, NGAMES = len(per_day), int(per_day.sum())

def fixed50(off, q):
    """Expected $ per fill at $50 cap (own impact incl.), per game, per year."""
    F = fills[off]; ev = []
    for r in F.itertuples():
        sh, cash = buy(r.L, 50.0)
        if sh: ev.append(q * sh - cash)
    ev = np.array(ev); return ev.mean() if len(ev) else 0.0, len(ev), ev

def simulate(off, q, f, start, corr, n_paths=300, game_cap=None):
    G = games_of(off); finals = []; geo = []; dds = []; ntr = []
    for _ in range(n_paths):
        eq = start; peak = start; mdd = 0.0; n = 0
        for g in per_day:
            cash = eq; pnl = 0.0
            for gi in RNG.integers(0, len(G), size=g):
                bets = G[gi]
                if not bets: continue
                game_lost = corr and (RNG.random() > q)
                gbud = game_cap * eq if game_cap else 1e18
                for b in bets:
                    if cash < 1 or gbud < 1: break
                    sh, out = buy(b["L"], min(f * eq, cash, gbud))
                    gbud -= out
                    if not sh: continue
                    won = (not game_lost) if corr else (RNG.random() < q)
                    cash -= out; pnl += (sh if won else 0.0) - out; n += 1
            eq += pnl; peak = max(peak, eq); mdd = min(mdd, eq / peak - 1)
            if eq < 1: break
        finals.append(eq); dds.append(mdd); ntr.append(n)
        geo.append((max(eq, 1e-9) / start) ** (1 / NDAYS) - 1)
    a = np.array
    return dict(final_med=np.median(finals), final_p5=np.percentile(finals, 5), final_p95=np.percentile(finals, 95),
                geo_med=100 * np.median(geo), geo_p5=100 * np.percentile(geo, 5), p_loss=np.mean(a(finals) < start),
                mdd_med=100 * np.median(dds), mdd_p95=100 * np.percentile(dds, 5), trades=np.median(ntr))

def run_capped():
    Q = {"backtest 99.2%": 0.992, "conservative 98.0%": 0.980, "stress 97.0%": 0.970}; sims = []
    for qn, q in Q.items():
        for corr in (False, True):
            for start in (100, 1000, 10000):
                for gc in (0.05, 0.10):
                    r = simulate(250, q, gc, start, corr, game_cap=gc); r.update(win_rate=qn, correlated=corr, start=start, game_cap=gc); sims.append(r)
    S = pd.DataFrame(sims); S.to_csv(f"{OUT}/l2_projection_compound_gamecap.csv", index=False); return S

if __name__ == "__main__" and len(sys.argv) > 1 and sys.argv[1] == "capped":
    S = run_capped(); print(S[["win_rate","correlated","start","game_cap","geo_med","geo_p5","final_med","final_p5","p_loss","mdd_med","mdd_p95","trades"]].round(2).to_string(index=False)); sys.exit()

if __name__ == "__main__":
    out = {}
    W = sig.win.astype(int)
    print(f"night: {len(sig)} signals, wins {W.sum()}; schedule {NDAYS} game days, {NGAMES} games (Nov 2025-Dec 2026)")
    for off in (50, 250):
        F = fills[off]; ok = F[F.cap_sh >= MINSH]
        print(f"+{off} ms: fillable {len(ok)}/55, depth<=limit shares median {ok.cap_sh.median():.0f}, $ capacity median {ok.cap_usd.median():.0f}, p25 {ok.cap_usd.quantile(.25):.0f}")
    Q = {"backtest 99.2%": 0.992, "conservative 98.0%": 0.980, "stress 97.0%": 0.970}
    rows = []
    for off in (250, 50):
        for qn, q in Q.items():
            m, n, ev = fixed50(off, q)
            fills_per_game = n / len(slugs)
            per_year = m * fills_per_game * NGAMES
            rows.append(dict(latency_ms=off, win_rate=qn, fills_per_game=round(fills_per_game, 2), ev_per_fill=round(m, 3),
                             usd_per_game_day=round(m * fills_per_game * NGAMES / NDAYS, 1), usd_total_span=round(per_year, 0)))
    fx = pd.DataFrame(rows); print("\nFixed $50 cap per fill (own impact, fee 5%, slip 0.5c):\n" + fx.to_string(index=False))
    # break-even win rate
    F = fills[250]; tot_sh = tot_cash = 0
    for r in F.itertuples():
        sh, c = buy(r.L, 50.0); tot_sh += sh; tot_cash += c
    print(f"\nbreak-even win rate at +250 ms, $50 cap: {tot_cash / tot_sh:.4f}  (avg all-in cost per share)")
    sims = []
    for qn, q in Q.items():
        for corr in (False, True):
            for start in (100, 1000, 10000):
                for f in (0.10, 0.25):
                    r = simulate(250, q, f, start, corr); r.update(win_rate=qn, correlated=corr, start=start, stake_frac=f); sims.append(r)
                    print(qn, "corr" if corr else "indep", start, f, {k: round(v, 3) for k, v in r.items() if isinstance(v, float)}, flush=True)
    S = pd.DataFrame(sims)
    fx.to_csv(f"{OUT}/l2_projection_fixed50.csv", index=False); S.to_csv(f"{OUT}/l2_projection_compound.csv", index=False)
    print("saved")
