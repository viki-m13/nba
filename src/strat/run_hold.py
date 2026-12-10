#!/usr/bin/env python3
"""HOLD runner for the frozen spec (results/strat/FROZEN_SPEC.md).  ONE-SHOT.  The author of this file has NOT run it on HOLD.

    python3 src/strat/run_hold.py --confirm-hold          # real run on split == 'HOLD' (game dates 2026-03-01 .. 2026-12-08)
    python3 src/strat/run_hold.py --selftest DEV           # same code path on DEV (loader/parity test, never touches HOLD)

It refuses to run if (a) any hashed file differs from results/strat/FROZEN_HASHES.json, (b) FROZEN_SPEC.md differs from the recorded hash,
(c) results/strat/HOLD_RESULT.md already exists (HOLD is run once).  HOLD fees = each market's own fee_rate column (NaN -> 0); flat 0.03 / 0.05
rows are in the stress table.
"""
import sys, os, json, hashlib, argparse
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
R = os.path.join(ROOT, "results", "strat")


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
    return h.hexdigest()


def verify_hashes():
    hp = os.path.join(R, "FROZEN_HASHES.json")
    if not os.path.exists(hp): sys.exit("REFUSING: FROZEN_HASHES.json missing")
    rec = json.load(open(hp))
    bad = []
    if sha(os.path.join(R, "FROZEN_SPEC.md")) != rec["spec_sha256"]: bad.append("FROZEN_SPEC.md")
    for rel, h in rec["files"].items():
        p = os.path.join(ROOT, rel)
        if not os.path.exists(p) or sha(p) != h: bad.append(rel)
    if bad: sys.exit("REFUSING TO RUN: hash mismatch for: " + ", ".join(bad))
    print("hash check OK:", len(rec["files"]), "files + spec")


ap = argparse.ArgumentParser()
ap.add_argument("--confirm-hold", action="store_true")
ap.add_argument("--selftest", choices=["DEV"])
a = ap.parse_args()
if not a.confirm_hold and not a.selftest: sys.exit("need --confirm-hold (real HOLD run) or --selftest DEV")
verify_hashes()

import numpy as np, pandas as pd
from common import *
from states import build_states, build_panel, bad_sync_games
from strategy import World
from evalfrozen import evaluate
import frozen as FZ

SPLIT = "HOLD" if a.confirm_hold else a.selftest
OUT = os.path.join(R, "HOLD_RESULT.md") if SPLIT == "HOLD" else None
if SPLIT == "HOLD" and os.path.exists(OUT): sys.exit("REFUSING: HOLD_RESULT.md already exists (HOLD is run once)")
if SPLIT == "DEV":
    MONTHS = FILL_MONTHS; SEASONS = (2026,); TAG = "HOLDSELFTEST_on_DEV"; outdir = os.path.join(os.environ.get("TMPDIR", "/tmp"), "hold_selftest"); os.makedirs(outdir, exist_ok=True)
    overrides = {}
else:
    pdir = f"{POLY}/fills"
    MONTHS = sorted(d.split("=")[1] for d in os.listdir(pdir) if d.startswith("ym=") and d.split("=")[1] >= "2026-03")
    SEASONS = (2026, 2027); TAG = "HOLD"; outdir = R
    overrides = {"market_fee": True}

TYPES = sorted({t for c in FZ.CONFIGS.values() for t in c["types"]})
m = pd.read_parquet(f"{POLY}/markets.parquet", columns=MCOLS, filters=[("split", "==", SPLIT)])
assert set(m.split.unique()) == {SPLIT}
m = m[m.market_type.isin(TYPES) & (m.n_fills > 0)].copy(); m["market_id"] = m.market_id.astype("int64")
f = load_fills(m.market_id, months=MONTHS)
S = build_states(m.espn_event_id.unique(), seasons=SEASONS)
bad = bad_sync_games(m, S)
m = m[~m.espn_event_id.isin(bad)]
n_unres = int(m.yes_final.isna().sum()); m = m[m.yes_final.notna()].reset_index(drop=True)
P = build_panel(m, S.reset_index(drop=True))
f = f[f.market_id.isin(m.market_id)]
w = World(m, S, f, P)
w.info = dict(split=SPLIT, n_markets=len(m), n_games=m.espn_event_id.nunique(), n_days=len(w.days), n_bad_sync_games=len(bad), n_unresolved=n_unres, n_fills=len(f),
              fill_months=MONTHS, seasons=SEASONS, fee="market fee_rate (NaN->0)" if overrides else "flat 0.03")
head = evaluate(w, TAG, outdir, overrides=overrides)
if SPLIT == "HOLD":
    lines = ["# HOLD_RESULT (single run of the frozen spec)\n", f"World: {w.info}\n",
             "Primary numbers = fills before the game's last ESPN play, base d=15 s, TTL 20 s, $50/signal cap, each market's own fee_rate.\n",
             "| config | n | trades/day | $/day @ $50 cap | c/share | win | Sharpe x sqrt200 | x sqrt252 | x sqrt365 | game-clustered t | worst game $ | pnl ex top-10 games | pass-bar |", "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for nm, h in head.items():
        if not h.get("n"): lines.append(f"| {nm} | 0 |"); continue
        chk = h["checks"]; lines.append(f"| {nm} | {h['n']} | {h['trades_per_day']:.2f} | {h['pnl_per_day']:.2f} | {h['c_per_share']:.2f} | {h['win_rate']:.3f} | {h['sharpe200']:.2f} | {h['sharpe252']:.2f} | {h['sharpe365']:.2f} | {h['t_game']:.2f} | {h['worst_game']:.2f} | {h['pnl_ex_top10']:.2f} | {sum(chk.values())}/{len(chk)} |")
    lines.append("\nPass-bar details, stress, placebos, per-type/month tables, compounding (frozen f), hand-checks: see HOLD_tables.md in this folder; per-config pass-bar flags in hold_headline.json.\n")
    open(OUT, "w").write("\n".join(lines))
    print("wrote", OUT)
else:
    for k, h in head.items(): print(k, h.get("n"), round(h.get("c_per_share", float("nan")), 3), round(h.get("sharpe200", float("nan")), 3))
