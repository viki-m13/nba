"""Shared loaders for the NBA strat work.  HARD RULE: only DEV/VAL markets are ever loaded (assert in load_markets)."""
import os, sys, numpy as np, pandas as pd
import pyarrow as pa, pyarrow.dataset as pads, pyarrow.compute as pc
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "src", "espn"))
POLY = "/home/user/nbadata/poly"
ESPN = "/home/user/nbadata/espn/corpus"
CACHE = "/home/user/nbadata/strat_cache"
os.makedirs(CACHE, exist_ok=True)
FILL_MONTHS = ["2025-10", "2025-11", "2025-12", "2026-01", "2026-02", "2026-03"]
ALLOWED = ("DEV", "VAL")
DEV_RANGE = ("2025-10-21", "2025-12-31")
VAL_RANGE = ("2026-01-01", "2026-02-28")

MCOLS = ['market_id', 'condition_id', 'market_type', 'line', 'yes_outcome', 'yes_team', 'player', 'yes_final', 'fee_rate',
         'game_start_ts', 'espn_event_id', 'split', 'game_date', 'away', 'home', 'n_fills', 'first_ts', 'last_ts', 'tick_size']


def load_markets(splits=("DEV",)):
    for s in splits:
        assert s in ALLOWED, f"split {s} is not allowed (HOLD is untouchable)"
    m = pd.read_parquet(f"{POLY}/markets.parquet", columns=MCOLS, filters=[("split", "in", list(splits))])
    assert set(m.split.unique()) <= set(ALLOWED)
    m = m[m.n_fills > 0].copy()
    m["market_id"] = m.market_id.astype("int64")
    return m.reset_index(drop=True)


def load_fills(market_ids, months=None):
    """Fills for given market ids only (months 2025-10..2026-03)."""
    ids = np.asarray(sorted(set(int(x) for x in market_ids)), dtype="int64")
    parts = []
    for ym in (months or FILL_MONTHS):
        d = pads.dataset(f"{POLY}/fills/ym={ym}", format="parquet")
        t = d.to_table(columns=["ts", "market_id", "yes_price", "size", "tby", "maker_id", "taker_id", "mtok"],
                       filter=pc.field("market_id").isin(pa.array(ids.astype("int32"))))
        parts.append(t.to_pandas())
    f = pd.concat(parts, ignore_index=True)
    f["market_id"] = f.market_id.astype("int64")
    assert set(f.market_id.unique()) <= set(ids.tolist())
    return f.sort_values(["market_id", "ts"], kind="stable").reset_index(drop=True)


def load_plays(espn_ids, seasons=(2026,)):
    ids = [str(x) for x in espn_ids]
    ps = [pd.read_parquet(f"{ESPN}/plays/season={s}/part.parquet", filters=[("espn_id", "in", ids)]) for s in seasons]
    return pd.concat(ps, ignore_index=True)


def load_games():
    return pd.read_parquet(f"{ESPN}/games.parquet")
