#!/usr/bin/env python3
"""VAL evaluation of the (<=3) frozen configs, ONE pass, no tuning.  Writes results/strat/VAL_tables.md."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from world import load_world
from evalfrozen import evaluate
from common import ROOT
split = sys.argv[1] if len(sys.argv) > 1 else "VAL"
assert split in ("VAL", "DEV")      # DEV is allowed for code-path tests; HOLD is never loaded here
R = os.path.join(ROOT, "results", "strat")
w = load_world(split)
head = evaluate(w, split, R)
for k, h in head.items(): print(k, {x: h.get(x) for x in ("n", "c_per_share", "sharpe200", "t_game", "win_rate", "pnl_per_day")})
