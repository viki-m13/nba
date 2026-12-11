"""Truth labels: ESPN scoring plays and Polymarket sports-WS score changes, per game."""
import numpy as np, pandas as pd, data

def espn_plays():
    E = pd.DataFrame(data.read_jl("espn"))
    E = E.sort_values(["game", "ord", "recv"]).drop_duplicates(["game", "ord"], keep="first")
    out = []
    for gm, d in E.groupby("game"):
        d = d.sort_values("ord"); hs, as_ = 0, 0
        for r in d.itertuples():
            if r.hs is None or np.isnan(r.hs): continue
            dh, da = r.hs - hs, r.as_ - as_
            if (dh > 0 or da > 0) and dh >= 0 and da >= 0 and dh + da <= 4:
                out.append(dict(game=gm, ord=r.ord, wc=r.wc, recv=r.recv, backfill=bool(r.backfill), period=r.period, clock=r.clock, dh=int(dh), da=int(da),
                                hs=int(r.hs), as_=int(r.as_), text=r.text))
                hs, as_ = r.hs, r.as_
            elif dh >= 0 and da >= 0:
                hs, as_ = r.hs, r.as_
    return pd.DataFrame(out)

def sports_changes():
    S = pd.DataFrame(data.read_jl("sports")).sort_values("recv")
    gid = {g["poly_game_id"]: g["slug"] for g in data.GAMES}
    S["game"] = S.gameId.map(gid)
    return S
