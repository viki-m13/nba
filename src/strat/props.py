"""Player-prop exact-hit panel: P(YES)=1 once the player's running pts/reb/ast (from ESPN plays) already exceeds the line.
No model for the not-yet-hit state (p = NaN there).  Only the 'already over' direction is exact (counts never decrease)."""
import re, unicodedata, numpy as np, pandas as pd
from common import *

STAT = {"player_points": "pts", "player_rebounds": "reb", "player_assists": "ast"}


def norm(s):
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"\b(jr|sr|ii|iii|iv)\b\.?", "", s)
    return re.sub(r"[^a-z]", "", s)


def build_prop_panel(markets, S):
    box = pd.read_parquet(f"{ESPN}/player_box.parquet", columns=["espn_id", "athlete_id", "name"])
    mk = markets[markets.market_type.isin(STAT)]
    out = []
    gidx = S.reset_index(drop=True).groupby("espn_id").indices
    for eid, X in mk.groupby("espn_event_id"):
        ix = gidx.get(eid)
        if ix is None: continue
        g = S.iloc[ix]
        b = box[box.espn_id == eid]; nm = {norm(n): a for n, a in zip(b.name, b.athlete_id)}
        a1 = g.a1.values; a2 = g.a2.values; sc = g.scoring_play.values; sv = g.score_value.values; isft = g.is_ft.values
        tt = g.type_text.values; txt = g.text.values
        cum = {"pts": {}, "reb": {}, "ast": {}}; hist = {"pts": {}, "reb": {}, "ast": {}}  # athlete -> list of (local idx, cum)
        for i in range(len(g)):
            if sc[i] and a1[i] == a1[i]:
                a = a1[i]; cum["pts"][a] = cum["pts"].get(a, 0) + int(sv[i]); hist["pts"].setdefault(a, []).append((i, cum["pts"][a]))
                if not isft[i] and "assists" in (txt[i] or "") and a2[i] == a2[i]:
                    b2 = a2[i]; cum["ast"][b2] = cum["ast"].get(b2, 0) + 1; hist["ast"].setdefault(b2, []).append((i, cum["ast"][b2]))
            elif tt[i] in ("Offensive Rebound", "Defensive Rebound") and a1[i] == a1[i]:
                a = a1[i]; cum["reb"][a] = cum["reb"].get(a, 0) + 1; hist["reb"].setdefault(a, []).append((i, cum["reb"][a]))
        for r in X.itertuples():
            a = nm.get(norm(r.player))
            if a is None: continue
            st = STAT[r.market_type]; k = int(np.floor(r.line)) + 1
            h = [i for (i, c) in hist[st].get(a, []) if c >= k]
            if not h: continue
            loc = np.arange(h[0], len(g))
            out.append(pd.DataFrame(dict(market_id=r.market_id, si=ix[loc], p=1.0, exact=True, typ=r.market_type)))
    return pd.concat(out, ignore_index=True) if out else pd.DataFrame(columns=["market_id", "si", "p", "exact", "typ"])
