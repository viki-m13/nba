import sys, time, json, numpy as np, pandas as pd, calendar
sys.path.insert(0, "/home/user/nba/src/maker")
import sim as S
games, res = S.load_meta()
def iso_ms(s): return calendar.timegm(__import__("time").strptime(s, "%Y-%m-%dT%H:%M:%SZ")) * 1000
_cache = {}
def gdata(gi):
    if gi not in _cache:
        _cache.clear(); _cache[gi] = (S.load_game(gi), S.game_static(games[gi], res))
    return _cache[gi]
def run_game(gi, P, rand_seed=None):
    (t, j, kind, side, px, sz), (nm, fam, dd, tick, yf) = gdata(gi)
    P = P.copy(); t0 = int(t[0]); P[S.P_T0] = t0
    P[S.P_STARTQ] = max(t0 + 60000, iso_ms(games[gi]["start"]) + 120000)
    nblk = int((t[-1] - t0) // 60000) + 2
    if rand_seed is None: mask = np.ones(nblk, np.int8)
    else:
        rng = np.random.default_rng(rand_seed); mask = (rng.random(nblk) < 0.5).astype(np.int8); P[S.P_RANDON] = 1
    FL = np.zeros((300000, 10))
    nf, st, sh = S.simulate(t, j, kind, side, px, sz, nm, fam, dd, tick, P, S.PROBIT, mask, FL)
    F = pd.DataFrame(FL[:nf], columns=["t", "j", "p", "sh", "ahead0", "tplace", "through", "prsz", "peq", "ahead_after"])
    F["game"] = gi; F["mk"] = (F.j // 2).astype(int); F["isno"] = (F.j % 2).astype(int)
    F["mtype"] = [games[gi]["markets"][k]["market_type"] for k in F.mk]
    yfin = yf[F.mk.values]; F["payoff"] = np.where(F.isno == 0, yfin, 1 - yfin)
    F["price"] = F.p / 1000.0; F["pnl"] = F.sh * (F.payoff - F.price)
    return F, st
if __name__ == "__main__":
    P = S.default_params()
    for gi in (int(a) for a in sys.argv[1:] or [4]):
        t0 = time.time(); F, st = run_game(gi, P); print(gi, "time", round(time.time() - t0, 1), "stats(placed,canc,rej,fills,prints,replaced)", st[:6], "nfills", len(F), "shares", F.sh.sum(), "pnl", F.pnl.sum())
