"""Stage 2: walk-forward selection / statistics / compounding on top of the stage-1 fills (same rules as src/wf/wf_run.py)."""
import sys, os, json, heapq
sys.path.insert(0, "/home/user/nba/src/exec")
import numpy as np, pandas as pd
import xengine as X
from engine import daily_stats
from grid import GRID, FROZEN_NAMES

SQ = np.sqrt(200)
D = json.load(open(f"{X.EXEC_CACHE}/days.json"))
ALL_DAYS = sorted({d for v in D.values() for d in v})
MONTHS = sorted({d[:7] for d in ALL_DAYS})
TEST_MONTHS = MONTHS[1:]
TEST_DAYS = [d for d in ALL_DAYS if d[:7] >= TEST_MONTHS[0]]
CFGS = list(GRID)
_cache = {}


def load(tag):
    if tag not in _cache:
        F = pd.read_parquet(f"{X.EXEC_CACHE}/merged/{tag}.parquet")
        F["cfg"] = pd.Categorical(F.cfg, categories=CFGS)
        _cache.clear(); _cache[tag] = F
    return _cache[tag]


def fee_rate(F, mode):
    fm = F.fr_mkt.values
    if mode == "A":      # headline: each market's own fee_rate; markets with no fee fields (pre 2026-03-30) get the 3% floor; zero_fees markets stay 0
        return np.where(np.isnan(fm), 0.03, fm)
    if mode == "B":      # walk-forward headline convention: max(market rate, 3%)
        return np.maximum(np.nan_to_num(fm, nan=0.0), 0.03)
    if mode == "C":      # flat 5% = current sports schedule (sports_fees_v3)
        return np.full(len(F), 0.05)
    if mode == "N":      # no fee
        return np.zeros(len(F))
    raise ValueError(mode)


def costed(F, fee="A", slip=0.0, cap=50.0):
    F = F.copy()
    px = np.minimum(F.price.values + slip, 0.999)
    sh = np.minimum(F.shares.values, cap / px)
    fr = fee_rate(F, fee)
    f = np.round(fr * sh * px * (1 - px), 5)
    F["px"] = px; F["sh"] = sh; F["fr"] = fr
    F["pnl"] = sh * (F.outcome.values - px) - f
    F["cost"] = sh * px
    F["shares"] = sh          # daily_stats uses `shares`
    return F


def sharpe_days(s, days):
    d = s.reindex(days, fill_value=0.0); sd = d.std(ddof=1)
    return d.mean() / sd * SQ if sd > 0 else np.nan


def select(F, M, min_train=50):
    """Expanding-window selection exactly as src/wf/wf_run.select (F has `pnl`, `shares`, `cfg`, `day`, `month`)."""
    tr = F[F.month < M]
    days = [d for d in ALL_DAYS if d[:7] < M]
    rows = []
    for name in CFGS:
        x = tr[tr.cfg == name]; n = len(x)
        s = x.groupby("day").pnl.sum()
        rows.append(dict(cfg=name, n_train=n, sharpe=sharpe_days(s, days) if n else np.nan, cps=100 * x.pnl.sum() / x.shares.sum() if n else np.nan))
    t = pd.DataFrame(rows)
    el = t[(t.n_train >= min_train) & t.sharpe.notna()]
    if el.empty: return None, t
    el = el.assign(_o=range(len(el))).sort_values(["sharpe", "cps", "_o"], ascending=[False, False, True])
    return el.iloc[0].cfg, t


def walk_forward(Fsel, Ftest=None):
    """Select each test month's config on Fsel (training data), trade it on Ftest (default = Fsel)."""
    Ftest = Fsel if Ftest is None else Ftest
    parts = []; chosen = {}
    for M in TEST_MONTHS:
        cfg, _ = select(Fsel, M)
        chosen[M] = cfg
        if cfg is not None:
            parts.append(Ftest[(Ftest.cfg == cfg) & (Ftest.month == M)])
    return (pd.concat(parts, ignore_index=True) if parts else Ftest.iloc[:0]), chosen


def stats(t, days=None, label=""):
    days = TEST_DAYS if days is None else days
    t = t.copy()
    if not len(t): return dict(label=label, n=0)
    r = daily_stats(t, days)
    d = t.groupby("day").pnl.sum().reindex(days, fill_value=0.0)
    eq = d.cumsum(); r["max_dd"] = float((eq - eq.cummax()).min())
    r["final_pnl"] = float(eq.iloc[-1]); r["label"] = label
    r["up_days_pct"] = float(100 * (d > 0).mean())
    return r


# ------------------------------------------------------------------ compounding (copy of src/strat/compound.simulate_bankroll + minimum order size)
def simulate_bankroll_min(fl, days, B0, f, slip=0.0, settle_delay=600, min_sh=X.MIN_SHARES):
    fl = fl.sort_values("fill_ts").reset_index(drop=True)
    px = np.minimum(fl.av_px.values + slip, 0.999)
    sh_av = fl.av_sh.values
    fr = fl.fr.values
    fee = fr * px * (1 - px)
    cash = B0; heap = []; rows = []
    days_sorted = sorted(days)
    ts = fl.fill_ts.values; end = fl.end.values; outc = fl.outcome.values; dayv = fl.day.values; eid = fl.espn_id.values
    for i in range(len(fl)):
        while heap and heap[0][0] <= ts[i]:
            cash += heapq.heappop(heap)[1]
        open_cost = sum(h[2] for h in heap) if heap else 0.0
        eq = cash + open_cost
        stake = min(f * eq, cash, sh_av[i] * px[i])
        if stake < 1.0 or px[i] <= 0 or stake / px[i] < min_sh:
            continue
        sh = stake / px[i]
        cash -= stake
        heapq.heappush(heap, (end[i] + settle_delay, sh * outc[i], stake))
        rows.append((dayv[i], stake, sh * (outc[i] - px[i] - fee[i]), bool(sh_av[i] * px[i] <= min(f * eq, cash + stake) + 1e-9), sh_av[i] * px[i]))
        cash -= sh * fee[i]
    tr = pd.DataFrame(rows, columns=["day", "stake", "pnl", "book_bound", "cap_usd"])
    if not len(tr): return pd.Series(1.0, index=days_sorted), tr, 0.0
    dp = tr.groupby("day").pnl.sum().reindex(days_sorted, fill_value=0.0)
    eq = B0 + dp.cumsum(); start = eq.shift(1).fillna(B0)
    gr = eq / start
    mdd = float(((eq - eq.cummax()) / eq.cummax()).min())
    return gr, tr, mdd


def compound(fl, slip=0.0, B0s=(100, 1000, 10000), f=0.25, min_sh=X.MIN_SHARES):
    out = []; curves = {}
    if not len(fl): return out, curves
    for B0 in B0s:
        gr, tr, mdd = simulate_bankroll_min(fl, TEST_DAYS, B0, f, slip=slip, min_sh=min_sh)
        gr = gr.reindex(TEST_DAYS).fillna(1.0)
        eq = B0 * gr.cumprod()
        out.append(dict(B0=B0, geo_pct_day=100 * (np.exp(np.log(gr).mean()) - 1), final=float(eq.iloc[-1]), max_dd_pct=100 * mdd, n_stakes=len(tr),
                        avg_stake=float(tr.stake.mean()) if len(tr) else np.nan, book_bound_pct=100 * float(tr.book_bound.mean()) if len(tr) else np.nan,
                        up_days_pct=100 * float((gr > 1 + 1e-12).mean())))
        curves[B0] = eq
    return out, curves


def capacity_bankroll(fl, f=0.25, slip=0.0):
    """Bankroll above which a stake of f*bankroll no longer fits the printed book: median / p25 of (book $ / f) over the traded fills."""
    px = np.minimum(fl.av_px.values + slip, 0.999)
    cap_usd = fl.av_sh.values * px
    return dict(cap_med=float(np.median(cap_usd) / f), cap_p25=float(np.percentile(cap_usd, 25) / f), cap_p75=float(np.percentile(cap_usd, 75) / f))
