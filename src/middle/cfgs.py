BASE = dict(d=2, slip=0.0, H=900, eps=0.0, fail="hold", tp=None, ml=True, W=120, J=0.06, mode="fade", e_mode="lock", placebo=None)
def mk(strat, lad, **kw):
    c = dict(BASE); c.update(strat=strat, lad=lad); c.update(kw); return c
ROUND1 = {
 "SA_lock_T": mk("A", "T", e_mode="lock", ml=False),
 "SA_lock_M": mk("A", "M", e_mode="lock"),
 "SA_ev_T":   mk("A", "T", e_mode="ev", ml=False),
 "SA_ev_M":   mk("A", "M", e_mode="ev"),
 "SB_fade_T": mk("B", "T", mode="fade", ml=False),
 "SB_follow_T": mk("B", "T", mode="follow", ml=False),
 "SB_fade_M": mk("B", "M", mode="fade"),
 "SB_follow_M": mk("B", "M", mode="follow"),
 "SC_ml_hold": mk("C", "M"),
 "SC_ml_exit": mk("C", "M", fail="exit"),
 "SC_ml_tp":   mk("C", "M", tp=0.04, fail="exit"),
 "SC_ml_noMLpartner": mk("C", "M", ml=False),
}
