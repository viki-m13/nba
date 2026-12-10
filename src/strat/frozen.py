"""The (at most) three configs carried to VAL, and the stake fraction f chosen on DEV.  This file is hashed in FROZEN_SPEC.md."""
from strategy import DEFAULT

NONML = ("total", "spread", "1h_moneyline", "1h_spread", "1h_total")
ALL6 = DEFAULT["types"]

CONFIGS = {
    # model lock harvest on thin ladder markets (totals / spreads / first-half) - ML excluded (efficient, placebo-level edge)
    "C1_LOCK_NONML": dict(types=NONML, p_min=0.97, edge=0.01, d=15, ttl=20, max_fills=1, cap=50.0, pre_only=True),
    # same engine, ML included, higher edge requirement
    "C2_LOCK_ALL": dict(types=ALL6, p_min=0.95, edge=0.02, d=15, ttl=20, max_fills=1, cap=50.0, pre_only=True),
    # model-free: only outcomes that are already arithmetically settled (total already over the line, 1H finished, ...)
    "C3_EXACT": dict(types=ALL6, p_min=0.99, edge=0.005, exact_only=True, d=15, ttl=20, max_fills=1, cap=50.0, pre_only=True),
}
# stake fraction of equity per signal for the compounding sim (chosen on DEV only; see DEV_REPORT.md section 7)
F_STAR = {"C1_LOCK_NONML": 0.25, "C2_LOCK_ALL": 0.25, "C3_EXACT": 0.25}
SWEEP_WINDOW_S = 10
SETTLE_DELAY_S = 600
