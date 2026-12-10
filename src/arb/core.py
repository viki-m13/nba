"""Pure helpers: fees, book parsing, depth walker. PAPER ONLY - no order code exists anywhere in this package."""
import math

NEAR_MAX_COST = 1.08


def fee_per_share(p, fe):
    """taker fee per share at price p. fe=(enabled, rate, exponent, assumed_flag).
    Docs: fee = C x feeRate x p x (1-p) (exponent 1 in feeSchedule)."""
    if not fe[0]:
        return 0.0
    return fe[1] * (p * (1.0 - p)) ** fe[2]


def parse_book(b):
    asks = sorted((float(x["price"]), float(x["size"])) for x in b.get("asks", []) if float(x["size"]) > 0)[:40]
    bids = sorted(((float(x["price"]), float(x["size"])) for x in b.get("bids", []) if float(x["size"]) > 0), reverse=True)[:40]
    try:
        ts = int(b.get("timestamp") or 0)
    except Exception:
        ts = 0
    try:
        ms = float(b.get("min_order_size") or 5)
    except Exception:
        ms = 5.0
    return ts, asks, bids, ms


def walk(legs, V, limit=None):
    """Walk the visible books of all legs in lock-step.
    legs: list of dict(lv=[(price,size)...] best-first, sell=bool, fe=fee tuple).
    Per set (one share of every leg):  marginal m = sum(buy: p+fee ; sell: -(p-fee)).
    gain/set = V - m  (V = guaranteed value of a set: payout for buy-structures, -1 for split-and-sell).
    Take sets while gain>0 (and m<=limit if given).  Returns dict or None."""
    n = len(legs)
    idx = [0] * n
    rem = [lg["lv"][0][1] if lg["lv"] else 0.0 for lg in legs]
    if any(not lg["lv"] for lg in legs):
        return None
    shares = 0.0
    profit = 0.0
    gross = 0.0      # sum price*shares over buy legs (ex fees) / proceeds for sell legs (negative cost)
    fees = 0.0
    capital = 0.0
    first_gain = None
    first_m = None
    leg_px_first = [lg["lv"][0][0] for lg in legs]
    leg_last = list(leg_px_first)
    leg_cost = [0.0] * n
    leg_sh = 0.0
    while True:
        m = 0.0
        fsum = 0.0
        sumpx = 0.0
        for i, lg in enumerate(legs):
            p = lg["lv"][idx[i]][0]
            f = fee_per_share(p, lg["fe"])
            fsum += f
            if lg["sell"]:
                m += -(p - f)
                sumpx -= p
            else:
                m += p + f
                sumpx += p
        g = V - m
        if first_gain is None:
            first_gain, first_m = g, m
        if g <= 1e-12 or (limit is not None and m > limit + 1e-12):
            break
        dq = min(rem)
        if dq <= 1e-9:
            break
        shares += dq
        profit += dq * g
        gross += dq * sumpx
        fees += dq * fsum
        capital += dq * (m if not any(lg["sell"] for lg in legs) else 1.0)
        for i, lg in enumerate(legs):
            leg_last[i] = lg["lv"][idx[i]][0]
            leg_cost[i] += dq * lg["lv"][idx[i]][0]
        for i, lg in enumerate(legs):
            rem[i] -= dq
            if rem[i] <= 1e-9:
                idx[i] += 1
                if idx[i] >= len(lg["lv"]):
                    return dict(shares=shares, profit=profit, gross=gross, fees=fees, capital=capital, first_gain=first_gain,
                                first_m=first_m, px_first=leg_px_first, px_last=leg_last, leg_cost=leg_cost)
                rem[i] = lg["lv"][idx[i]][1]
    if shares <= 0:
        return dict(shares=0.0, profit=0.0, gross=0.0, fees=0.0, capital=0.0, first_gain=first_gain, first_m=first_m,
                    px_first=leg_px_first, px_last=leg_last, leg_cost=leg_cost)
    return dict(shares=shares, profit=profit, gross=gross, fees=fees, capital=capital, first_gain=first_gain, first_m=first_m,
                px_first=leg_px_first, px_last=leg_last, leg_cost=leg_cost)
