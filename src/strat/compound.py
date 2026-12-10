"""Capacity-aware compounding simulation (PREREG addendum)."""
import numpy as np, pandas as pd


def add_capacity(fl, tape, window_s=10, size_frac=0.5):
    """For each simulated fill, sum printed size available at <= limit in the same (market, side) prints within `window_s`
    seconds after the fill print (including it), 50% of each print.  Returns vwap price and shares available."""
    pi = fl.pi.values; lim = fl.limit.values; n = len(tape.key)
    avail = np.zeros(len(fl)); vw = np.zeros(len(fl))
    for k in range(len(fl)):
        j = pi[k]; key = tape.key[j]; t0 = tape.ts[j]; s = 0.0; cs = 0.0
        while j < n and tape.key[j] == key and tape.ts[j] <= t0 + window_s:
            if tape.price[j] <= lim[k]:
                q = size_frac * tape.size[j]; s += q; cs += q * tape.price[j]
            j += 1
        avail[k] = s; vw[k] = cs / s if s > 0 else np.nan
    out = fl.copy(); out["avail_sh"] = avail; out["avail_px"] = vw
    return out


def simulate_bankroll(fl, days, B0, f, fee_rate=0.03, settle_delay=600, cap_usd=None, use_sweep=True, slip=0.0):
    """Event-driven: fills in fill-time order; stake$ = min(f*equity, cash, avail$ [, cap_usd]); positions settle at game end+delay.
    Returns (daily growth Series, trades DataFrame, max drawdown of equity)."""
    fl = fl.sort_values("fill_ts").reset_index(drop=True)
    px = (fl.avail_px.values if use_sweep else fl.px.values) + slip
    sh_av = fl.avail_sh.values if use_sweep else fl.shares.values
    px = np.minimum(px, 0.999)
    fr = fl.fee_rate_used.values if "fee_rate_used" in fl.columns else fee_rate
    fee = fr * px * (1 - px)
    cash = B0; open_ = []  # (settle_ts, payoff$, day)
    equity_day_start = {}; day_last_eq = {}
    rows = []; eq_curve = []
    cur_day = None; peak = B0; mdd = 0.0
    days_sorted = sorted(days)
    eq_end = {}
    import heapq
    heap = []
    def settle_until(ts):
        nonlocal cash
        while heap and heap[0][0] <= ts:
            st, pay, d, _c = heapq.heappop(heap); cash += pay
    equity_open_cost = 0.0
    open_cost = {}
    for i in range(len(fl)):
        r = fl.iloc[i]; ts = r.fill_ts
        settle_until(ts)
        open_cost_total = sum(c for (_, _, _, c) in heap) if heap else 0.0
        eq = cash + open_cost_total
        if r.day not in equity_day_start: equity_day_start[r.day] = eq
        stake = min(f * eq, cash, sh_av[i] * px[i])
        if cap_usd is not None: stake = min(stake, cap_usd)
        if stake < 1.0 or px[i] <= 0:  # below minimum order $1
            continue
        sh = stake / px[i]
        cash -= stake
        pay = sh * r.outcome
        heapq.heappush(heap, (r.end + settle_delay, pay, r.day, stake))
        rows.append(dict(day=r.day, stake=stake, shares=sh, px=px[i], outcome=r.outcome, pnl=sh * (r.outcome - px[i] - fee[i]) , espn_id=r.espn_id, eq=eq, book_bound=bool(sh_av[i] * px[i] <= min(f * eq, cash) + 1e-9)))
        # fee is paid at purchase
        cash -= sh * fee[i]
    settle_until(1 << 60)
    # daily growth: replay in day order using realized per-trade pnl (settled same day)
    tr = pd.DataFrame(rows)
    if len(tr) == 0:
        return pd.Series(1.0, index=days_sorted), tr, 0.0
    # equity at day starts: need sequential equity; recompute via cumulative P&L by game-day (positions settle same night)
    dpnl = tr.groupby("day").pnl.sum().reindex(days_sorted, fill_value=0.0)
    eq = B0 + dpnl.cumsum()
    start = eq.shift(1).fillna(B0)
    growth = eq / start
    peak = eq.cummax(); mdd = float(((eq - peak) / peak).min())
    return growth, tr, mdd
