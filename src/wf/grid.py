"""Fixed candidate grid + variants (see results/wf/WF_SPEC.md)."""
import wfworld  # sets sys.path to src/strat
import frozen as FZ
NONML, ALL6 = FZ.NONML, FZ.ALL6
BASE = dict(d=15, ttl=20, max_fills=1, cap=50.0, pre_only=True)
GRID = {}
for tn, ty in (("NONML", NONML), ("ALL6", ALL6)):
    for p in (0.95, 0.97, 0.98):
        for e in (0.01, 0.02):
            GRID[f"L_{tn}_p{p}_e{e}"] = dict(types=ty, p_min=p, edge=e, **BASE)
for p in (0.98, 0.99):
    for e in (0.005, 0.01):
        GRID[f"X_p{p}_e{e}"] = dict(types=ALL6, p_min=p, edge=e, exact_only=True, **BASE)
FROZEN_NAMES = {"C1_LOCK_NONML": "L_NONML_p0.97_e0.01", "C2_LOCK_ALL": "L_ALL6_p0.95_e0.02", "C3_EXACT": "X_p0.99_e0.005"}
VARIANTS = {"base": {}, "slip1": dict(slip=0.01), "slip2": dict(slip=0.02), "d30": dict(d=30)}
for k, g in FROZEN_NAMES.items():
    assert dict(FZ.CONFIGS[k]) == GRID[g], (k, dict(FZ.CONFIGS[k]), GRID[g])
